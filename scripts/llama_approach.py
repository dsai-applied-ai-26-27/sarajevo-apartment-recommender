"""RentalFinder, our approach: Llama 3.1 8B Instruct extraction + rule filter + Llama re-ranking.

Same inputs, outputs and evaluation as the baseline (scripts/baseline.py):
  input   the request TEXT only (the form's page-2 answers are never shown to the system; they stay the
          ground truth for violation rate@5 and the must-have 0-rule),
  listings the same frozen CITY Nekretnine file, 433 listings after b.prepare_listings,
  output  top-5 per request in the same table as b.rank (request_id, method, rank, listing_key, score),
  metric  nDCG@5 with the must-have 0-rule (b.apply_must_have_rule), violation and unverified rate@5.

Pipeline (literature matrix, Week 7):
1. Extraction. Llama reads the request and returns JSON: budget, area range, rooms (stated, preferred or
   implied by the number of people), pets, "not on the ground floor", wanted parts of the city, other wishes.
   Budget and area numbers are only kept if they appear in the request text (no invented numbers); otherwise
   the baseline rules' value is used (b.parse_request). The room count is not checked this way, because it can
   be implied by the number of people. Pets: rules OR Llama.
2. Hard filter. Listings that break an extracted hard constraint are removed, with the same check as the
   baseline (b.check), plus max area and ground floor. Soft wishes ("po mogucnosti dvosoban") never remove.
3. Candidates. The survivors are scored by the same TF-IDF word overlap as the baseline plus small fixed
   bonuses for a wanted part of the city and a preferred room count; the best N_CANDIDATES go on.
4. Re-ranking (Hou et al. 2024). Llama sees the request and the candidates as short cards and returns the
   best five IDs. Done N_SHUFFLES times with the candidates in different random orders; the lists are merged
   by Borda count; IDs that are not candidates are dropped; empty slots are filled in candidate order.
   For a request that needs pets, listings that allow pets come first (same rule as the baseline).

All Llama calls use greedy decoding and are cached by prompt, so a re-run gives the same lists.
Every setting below was fixed on 28 December 2026, before the first run on the development requests.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import baseline as b

MODEL_ID = "meta-llama/Llama-3.1-8B-Instruct"
PROMPT_VERSION = "2026-12-28-v1"
METHOD = "llama"
K = b.K
SEED = b.SEED
N_CANDIDATES = 15
N_SHUFFLES = 3
AREA_BONUS = 0.20          # wanted part of the city found in the listing's municipality / neighbourhood / title
ROOMS_WISH_BONUS = 0.10    # preferred (not required) room count matches
DESC_CHARS = 350           # description characters shown per listing card

# ------------------------------------------------------------------ prompts
# The examples are written by the team for this prompt. None of them is a development or test request.
EXTRACT_SYSTEM = """You read apartment rental requests written in Bosnian, Croatian or Serbian (Sarajevo).
Return ONLY one JSON object, no other text, with exactly these keys:
{"max_price": number or null, "min_area": number or null, "max_area": number or null,
 "rooms": integer or null, "rooms_min": true/false, "rooms_soft": true/false,
 "pets": true/false, "no_ground_floor": true/false,
 "areas": [strings], "wishes": [strings]}
Rules:
- max_price: the highest monthly rent in KM the person states ("do 700 KM", "budzet 500-600" -> 600). null if not stated.
- min_area / max_area: size in m2 ("od 50 do 60 m2" -> 50 and 60; "najmanje 70 kvadrata" -> 70 and null). null if not stated.
- rooms: number of rooms as named in Sarajevo listings: garsonjera/jednosoban = 1, dvosoban = 2, trosoban = 3,
  cetverosoban = 4. If rooms are given as bedrooms ("jedna spavaca soba", "dvije spavace sobe"), use that number
  with rooms_min true. "odvojena spavaca soba" = 2 with rooms_min true.
  If only the number of people is given, rooms = number of people minus 1 (at least 2), with rooms_min true.
- rooms_min: true if more rooms are also fine ("najmanje", "ili vise", or implied by the number of people).
- rooms_soft: true if the room count is only a wish ("po mogucnosti", "pozeljno", "ako moze"), false if required.
- pets: true only if the person has a pet or needs pets to be allowed ("imam psa", "pet friendly").
- no_ground_floor: true only if the person rejects the ground floor ("ne prizemlje", "nije u prizemlju").
- areas: parts of Sarajevo the person wants, as written (e.g. "Centar", "Grbavica", "Novo Sarajevo"). [] if none.
- wishes: up to 6 short phrases for everything else that matters (furnished, balcony, parking, quiet, near tram...).
Never guess a number that is not in the request."""

EXTRACT_EXAMPLES = [
    ("Trazim dvosoban namjesten stan na Grbavici ili Hrasnom do 750 KM, imam macku. Nikako prizemlje, bitan mi je balkon.",
     {"max_price": 750, "min_area": None, "max_area": None, "rooms": 2, "rooms_min": False, "rooms_soft": False,
      "pets": True, "no_ground_floor": True, "areas": ["Grbavica", "Hrasno"], "wishes": ["namjesten", "balkon"]}),
    ("Nas troje studenata trazi stan blizu Kampusa, po mogucnosti sa parkingom i centralnim grijanjem.",
     {"max_price": None, "min_area": None, "max_area": None, "rooms": 2, "rooms_min": True, "rooms_soft": False,
      "pets": False, "no_ground_floor": False, "areas": ["Kampus"], "wishes": ["parking", "centralno grijanje"]}),
    ("Stan od 70 do 90 kvadrata u Starom Gradu, po mogucnosti trosoban, budzet 1.200 KM.",
     {"max_price": 1200, "min_area": 70, "max_area": 90, "rooms": 3, "rooms_min": False, "rooms_soft": True,
      "pets": False, "no_ground_floor": False, "areas": ["Stari Grad"], "wishes": []}),
]

RERANK_SYSTEM = """You help people in Sarajevo find a long-term rental apartment.
You get one request and a numbered list of candidate apartments. All of them already pass the hard filters
that could be read from the request. Choose the 5 apartments that fit the request best, best first.
Judge by everything the person asks for: part of the city, size, rooms, furnishing, heating, balcony, parking,
floor, quiet, transport and other wishes. Return ONLY JSON: {"ranking": [id, id, id, id, id]} using the ids shown."""


def extract_messages(request_text: str) -> list[dict]:
    msgs = [{"role": "system", "content": EXTRACT_SYSTEM}]
    for text, out in EXTRACT_EXAMPLES:
        msgs += [{"role": "user", "content": f"Request: {text}"},
                 {"role": "assistant", "content": json.dumps(out, ensure_ascii=False)}]
    msgs.append({"role": "user", "content": f"Request: {request_text.strip()}"})
    return msgs


def card(lst: pd.Series) -> str:
    def v(x, unit=""):
        return f"{x}{unit}" if str(x).strip() not in ("", "nan") else "?"
    floor = v(lst.get("floor", ""))
    desc = re.sub(r"\s+", " ", str(lst.get("description_anonymized", "")))[:DESC_CHARS]
    return (f"[{lst.key}] {lst.title} | {v(lst.get('price_raw', ''))} | area {v(lst.get('area_m2', ''), ' m2')} | "
            f"rooms {v(lst.get('rooms', ''))} | {v(lst.get('municipality', ''))}, {v(lst.get('neighborhood', ''))} | "
            f"floor {floor} | {v(lst.get('furnished_title', ''))} | features: {str(lst.get('features', '')).replace('|', ', ')}"
            f" | {desc}")


def rerank_messages(request_text: str, cards: list[str]) -> list[dict]:
    body = f"Request: {request_text.strip()}\n\nCandidates:\n" + "\n".join(cards)
    return [{"role": "system", "content": RERANK_SYSTEM}, {"role": "user", "content": body}]


# ------------------------------------------------------------------ the model (Colab, T4) and the cache
class LlamaChat:
    """Llama 3.1 8B Instruct in 4-bit (bitsandbytes NF4, fp16 compute: a T4 has no bf16). Greedy decoding."""

    def __init__(self, token: str | None, model_id: str = MODEL_ID, quantize_4bit: bool = True):
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        self.torch, self.model_id = torch, model_id
        self.tok = AutoTokenizer.from_pretrained(model_id, token=token)
        kw = {"token": token}
        if quantize_4bit:
            kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                           bnb_4bit_compute_dtype=torch.float16,
                                                           bnb_4bit_use_double_quant=True)
            kw["device_map"] = "auto"
        major, minor = (int(x) for x in transformers.__version__.split(".")[:2])
        kw["dtype" if (major, minor) >= (4, 56) else "torch_dtype"] = torch.float16 if quantize_4bit else torch.float32
        self.model = AutoModelForCausalLM.from_pretrained(model_id, **kw)
        self.model.eval()

    def __call__(self, messages: list[dict], max_new_tokens: int = 200) -> str:
        ids = self.tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt",
                                           return_dict=True).to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**ids, max_new_tokens=max_new_tokens, do_sample=False, temperature=None,
                                      top_p=None, pad_token_id=self.tok.eos_token_id)
        return self.tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()


class Cache:
    """Answers stored by a hash of (model, prompt version, messages), so a re-run reproduces the same lists
    without the GPU. Kept as JSON on Drive next to the other results."""

    def __init__(self, path=None):
        self.path, self.data = path, {}
        if path is not None and path.exists():
            self.data = json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def key(model_id, messages):
        raw = json.dumps([model_id, PROMPT_VERSION, messages], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def ask(self, llm, model_id, messages, max_new_tokens):
        k = self.key(model_id, messages)
        if k not in self.data:
            if llm is None:
                raise RuntimeError("Answer not in the cache and no model loaded.")
            self.data[k] = {"messages": messages, "answer": llm(messages, max_new_tokens)}
            self.save()
        return self.data[k]["answer"]

    def save(self):
        if self.path is not None:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ parsing Llama's answers
def parse_json(text: str):
    """First JSON object in the answer, or None."""
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return None
    s = m.group(0)
    for cand in (s, re.sub(r",\s*([}\]])", r"\1", s)):          # tolerate a trailing comma
        try:
            return json.loads(cand)
        except json.JSONDecodeError:
            continue
    return None


def _number(x):
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.search(r"\d[\d.,]*", str(x))
    return b._num(m.group(0)) if m else None


def _grounded(value, text: str) -> bool:
    """A number is kept only if it is written in the request (e.g. 1200 as '1200', '1.200' or '1,200')."""
    if value is None:
        return False
    digits = re.findall(r"\d[\d.,]*", text)
    nums = {b._num(d) for d in digits if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})*|\d+(?:[.,]\d+)?", d)}
    nums |= {float(re.sub(r"\D", "", d)) for d in digits if re.sub(r"\D", "", d)}
    return float(value) in nums


def merge_constraints(request_text: str, llm: dict | None) -> dict:
    """Constraint dict for b.check (+ max_area, no_ground_floor, soft wishes). Llama numbers only if grounded."""
    rule = b.parse_request(request_text)
    llm = llm or {}
    c = dict(rule)
    c.update({"max_area": None, "no_ground_floor": False, "rooms_wish": None, "areas": [], "wishes": [],
              "source": {}})
    for f in ("max_price", "min_area", "max_area"):
        v = _number(llm.get(f))
        if _grounded(v, request_text):
            c[f], c["source"][f] = v, "llama"
        elif rule.get(f) is not None:
            c["source"][f] = "rules"
    if c["min_area"] is not None and c["max_area"] is not None and c["max_area"] < c["min_area"]:
        c["max_area"] = None
    r = llm.get("rooms")
    r = int(r) if isinstance(r, (int, float)) and not isinstance(r, bool) and 1 <= r <= 6 else None
    if r is not None:
        if llm.get("rooms_soft"):        # only a wish: never filter on it, rank it up a little
            c["rooms"], c["rooms_min"], c["rooms_wish"], c["source"]["rooms"] = None, False, r, "llama (wish)"
        else:
            c["rooms"], c["rooms_min"], c["source"]["rooms"] = r, bool(llm.get("rooms_min")), "llama"
    elif rule["rooms"] is not None:
        c["source"]["rooms"] = "rules"
    c["pets"] = bool(rule["pets"] or llm.get("pets") is True)
    c["no_ground_floor"] = llm.get("no_ground_floor") is True
    c["areas"] = [str(a) for a in (llm.get("areas") or []) if str(a).strip()][:6]
    c["wishes"] = [str(w) for w in (llm.get("wishes") or []) if str(w).strip()][:6]
    return c


GROUND = re.compile(r"\bprizem")


def ground_floor(lst: pd.Series) -> str:
    """'yes' if the listing is on the ground floor (no floor number and the text says prizemlje), 'no' if it
    has a floor number of 1 or more, otherwise 'unknown'."""
    f = str(lst.get("floor", "")).strip()
    if f.isdigit():
        return "no" if int(f) >= 1 else "yes"
    return "yes" if GROUND.search(b.fold(lst.get("doc", ""))) else "unknown"


def check(lst: pd.Series, c: dict) -> tuple[list[str], list[str]]:
    broken, unver = b.check(lst, c)
    if c.get("max_area") is not None:
        if pd.isna(lst.area):
            unver.append("area")
        elif lst.area > c["max_area"]:
            broken.append("area")
    if c.get("no_ground_floor"):
        g = ground_floor(lst)
        if g == "yes":
            broken.append("floor")
        elif g == "unknown":
            unver.append("floor")
    return broken, unver


def _loc_tokens(lst: pd.Series) -> list[str]:
    return re.findall(r"[a-z]+", b.fold(f"{lst.get('municipality', '')} {lst.get('neighborhood', '')} {lst.get('title', '')}"))


def area_match(lst: pd.Series, areas: list[str]) -> bool:
    """Wanted part of the city named in the listing's municipality, neighbourhood or title.
    Prefix match on word stems, so 'Grbavice' finds 'Grbavica' and 'Malte' finds 'Dolac Malta'."""
    toks = _loc_tokens(lst)
    for a in areas:
        words = [w for w in re.findall(r"[a-z]+", b.fold(a)) if len(w) >= 4 and w not in {"grad", "sarajev", "sarajevo", "blizu"}]
        if not words:
            continue
        if all(any(t.startswith(w[: max(4, len(w) - 2)]) for t in toks) for w in words):
            return True
    return False


# ------------------------------------------------------------------ the method
def extract(requests: pd.DataFrame, llm, cache: Cache, model_id: str = MODEL_ID) -> pd.DataFrame:
    rows = []
    for _, req in requests.iterrows():
        ans = cache.ask(llm, model_id, extract_messages(req["request_text"]), 300)
        parsed = parse_json(ans)
        c = merge_constraints(req["request_text"], parsed)
        rows.append({"request_id": req["request_id"], "llama_json_ok": parsed is not None, "llama_raw": ans,
                     "constraints": c})
    return pd.DataFrame(rows)


def rank(listings: pd.DataFrame, requests: pd.DataFrame, extracted: pd.DataFrame, llm, cache: Cache,
         model_id: str = MODEL_ID, k: int = K, use_rerank: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (top-k table in b.rank's format, per-request log)."""
    vec = TfidfVectorizer(analyzer=b.analyzer(True))
    X = vec.fit_transform(listings["doc"])
    cons = dict(zip(extracted.request_id, extracted.constraints))
    by_key = listings.set_index("key")
    rows, log = [], []
    for _, req in requests.iterrows():
        rid, c = req["request_id"], cons[req["request_id"]]
        sims = cosine_similarity(vec.transform([req["request_text"]]), X).ravel()
        cand = []
        for i, (_, lst) in enumerate(listings.iterrows()):
            broken, _ = check(lst, c)
            if broken:
                continue
            s = sims[i] + AREA_BONUS * area_match(lst, c["areas"])
            if c["rooms_wish"] is not None and lst.rooms_n == c["rooms_wish"]:
                s += ROOMS_WISH_BONUS
            cand.append((-s, lst.key))
        cand = [key for _, key in sorted(cand)][:N_CANDIDATES]
        retrieval_pos = {key: i for i, key in enumerate(cand)}
        points = {key: 0.0 for key in cand}
        n_valid = []
        if use_rerank and len(cand) > 0:
            seed = SEED + int(hashlib.sha256(str(rid).encode()).hexdigest()[:8], 16) % 10_000
            rng = np.random.default_rng(seed)
            for s in range(N_SHUFFLES):
                order = list(cand) if s == 0 else list(rng.permutation(cand))
                cards = [card(_row(by_key, key)) for key in order]
                ans = cache.ask(llm, model_id, rerank_messages(req["request_text"], cards), 80)
                ids = _ids_from_answer(ans, set(cand))
                n_valid.append(len(ids))
                for pos, key in enumerate(ids[:k]):
                    points[key] += k - pos          # Borda: 5 points for first place ... 1 for fifth
        ordered = sorted(cand, key=lambda key: (-points[key], retrieval_pos[key]))
        if c["pets"]:                               # same rule as the baseline: verified pets first
            ordered = sorted(ordered, key=lambda key: 0 if by_key.loc[key, "pets_status"] == "yes" else 1)
        for r, key in enumerate(ordered[:k], 1):
            rows.append({"request_id": rid, "method": METHOD, "rank": r, "listing_key": key,
                         "score": round(points[key], 2)})
        log.append({"request_id": rid, "candidates": len(cand), "valid_ids_per_shuffle": n_valid,
                    "constraints": {x: c[x] for x in ("max_price", "min_area", "max_area", "rooms", "rooms_min",
                                                      "rooms_wish", "pets", "no_ground_floor", "areas")}})
    return pd.DataFrame(rows), pd.DataFrame(log)


def _row(by_key: pd.DataFrame, key) -> pd.Series:
    row = by_key.loc[key].copy()
    row["key"] = key
    return row


def _ids_from_answer(ans: str, cand: set) -> list:
    """IDs in Llama's answer that are real candidates, in order, without repeats. Others are dropped."""
    parsed = parse_json(ans)
    raw = parsed.get("ranking", []) if isinstance(parsed, dict) else []
    if not raw:
        raw = re.findall(r"\d{5,}", ans)
    out = []
    for x in raw:
        x = str(x).strip().strip("[]")
        if x in cand and x not in out:
            out.append(x)
    return out


# ------------------------------------------------------------------ evaluation helpers
def extraction_table(extracted: pd.DataFrame, requests: pd.DataFrame) -> pd.DataFrame:
    """Extracted hard constraints next to the page-2 answers (gold). Gold is only read here, for checking."""
    gold = {r["request_id"]: b.gold_constraints(r) for _, r in requests.iterrows()}
    rule = {r["request_id"]: b.parse_request(r["request_text"]) for _, r in requests.iterrows()}
    rows = []
    for _, e in extracted.iterrows():
        c, g, rl = e.constraints, gold[e.request_id], rule[e.request_id]
        rows.append({"request_id": e.request_id, "json_ok": e.llama_json_ok,
                     "price (rules / ours / page 2)": f"{rl['max_price']} / {c['max_price']} / {g['max_price']}",
                     "area (rules / ours / page 2)": f"{rl['min_area']} / {c['min_area']}-{c['max_area']} / {g['min_area']}",
                     "rooms (rules / ours / page 2)": f"{rl['rooms']} / {c['rooms'] or ('wish ' + str(c['rooms_wish']) if c['rooms_wish'] else None)}"
                                                      f"{'+' if c['rooms_min'] else ''} / {g['rooms']}{'+' if g['rooms_min'] else ''}",
                     "pets (rules / ours / page 2)": f"{rl['pets']} / {c['pets']} / {g['pets']}",
                     "no ground floor": c["no_ground_floor"], "areas": ", ".join(c["areas"])})
    return pd.DataFrame(rows)


def new_pairs(top: pd.DataFrame, ratings: pd.DataFrame) -> pd.DataFrame:
    """Rows of `top` whose (request, listing) pair has not been rated yet."""
    have = set(zip(ratings.request_id.astype(str), ratings.listing_key.astype(str)))
    mask = [(q, str(k)) not in have for q, k in zip(top.request_id.astype(str), top.listing_key)]
    return top[mask]


def bootstrap(values: np.ndarray, n: int = 2000) -> tuple[float, float]:
    s = pd.Series(values)
    boot = [s.sample(frac=1, replace=True, random_state=i).mean() for i in range(n)]
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))

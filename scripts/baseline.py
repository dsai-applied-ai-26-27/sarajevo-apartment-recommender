"""RentalFinder baseline: word overlap + hard-constraint rules.

1. Hard constraints (max price, min area, rooms, pets) are read from the request TEXT with simple rules.
   The page-2 answers of the form are NOT given to the system; they are the ground truth used only to
   measure violations.
2. Listings that provably break a parsed constraint are removed.
3. The rest are ranked by TF-IDF cosine similarity (word overlap) between request and listing text,
   after lowercasing, diacritic folding and (optionally) light suffix stemming.
   For a request that requires pets, listings that say pets are allowed come first; listings that do not
   mention pets are kept but ranked after them (they are unverified, not broken).

Trivial reference (method="trivial"): the same rules, but the surviving listings in a fixed random order
(seed 2026). It shows how much the word overlap adds on top of the rules.

Evaluation helpers: violation rate@5 and unverified rate@5 against the page-2 answers, and nDCG@5 from
two raters' 0-3 relevance ratings of the pooled top-5 lists.
"""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

K = 5

# ------------------------------------------------------------------ text normalisation
FOLD = str.maketrans({"č": "c", "ć": "c", "š": "s", "ž": "z", "đ": "dj"})
STOP = set("""i u na za sa s se je su da od do ili a ali kao sto što koji koja koje ovo ovaj taj to bi
biti sam smo ste mi vi oni ona on me mi mene nam vam ga je li ne ni po pri iz uz kod te
stan stana stanu""".split())
# Light suffix stripping for Bosnian/Croatian, longest suffix first. A simplified version of the
# rule-based approach of Ljubešić, Boras & Kubelka (2007), not their full stemmer.
SUFFIXES = sorted("""ovima evima ama ima ima ijeg ijem ijih ijim ijoj ijom ega emu ima oga omu ome
ih im om og oj om em ama ima ija ije iji iju a e i o u""".split(), key=len, reverse=True)


def fold(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text).lower())
    return text.translate(FOLD)


def stem(token: str) -> str:
    for suf in SUFFIXES:
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            return token[: -len(suf)]
    return token


def analyzer(use_stemming: bool):
    def tokens(text: str) -> list[str]:
        toks = [t for t in re.findall(r"[a-z0-9]+", fold(text)) if t not in STOP and len(t) > 1]
        return [stem(t) for t in toks] if use_stemming else toks
    return tokens


# ------------------------------------------------------------------ constraints from request text
WORD_ROOMS = {"garsonjer": 1, "jednosob": 1, "dvosob": 2, "trosob": 3, "cetverosob": 4, "petosob": 5}
NUM_WORDS = {"jedn": 1, "dvij": 2, "dva": 2, "tri": 3, "cetir": 4}
PETS_REQ = re.compile(r"ljubim|\bpas\b|\bpsa\b|\bpsom\b|\bmac(?:k|ak|ka|ku|kom|ke)|\bkucn\w* ljub")


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def parse_request(text: str) -> dict:
    t = fold(text)
    c = {"max_price": None, "min_area": None, "rooms": None, "rooms_min": False, "pets": False}

    prices = [_num(m.group(1)) for m in re.finditer(r"(\d[\d.,]*)\s*(?:km|kм|maraka|bam)\b", t)]
    if not prices:  # "budzet 800", "do 700" with no currency, if it is clearly not m2/rooms
        prices = [_num(m.group(1)) for m in re.finditer(
            r"(?:budzet\w*|kirij\w*|cijen\w*|najvise|maksimalno|max)\D{0,15}(\d{3,4})(?!\s*(?:m2|m²|kvad))", t)]
    prices = [p for p in prices if 100 <= p <= 10000]
    if prices:
        c["max_price"] = max(prices)

    areas = [_num(m.group(1)) for m in re.finditer(r"(\d{2,3})\s*(?:m2|m²|m\^2|kvadrat|kv\b|metara kvadrat)", t)]
    if areas:
        c["min_area"] = min(areas)

    for stem_, n in WORD_ROOMS.items():
        if stem_ in t:
            c["rooms"] = n
    m = re.search(r"(\d|" + "|".join(NUM_WORDS) + r")\w*\s+(?:sob|spavac)", t)
    if c["rooms"] is None and m:
        g = m.group(1)
        c["rooms"] = int(g) if g.isdigit() else NUM_WORDS[g]
    rooms_word = r"(?:\w*sob\w*|garsonjer\w*|\d\s*sob\w*)"
    if c["rooms"] is not None and re.search(
            r"(?:najmanje|barem|\bbar\b|\bmin\w*)\s+(?:\w+\s+)?" + rooms_word + r"|" + rooms_word + r"\s+ili\s+(?:vec|vise)", t):
        c["rooms_min"] = True

    c["pets"] = bool(PETS_REQ.search(t))
    return c


# ------------------------------------------------------------------ gold constraints from form page 2
def gold_constraints(row: pd.Series) -> dict:
    """Page-2 answers -> constraint dict (same keys as parse_request). Empty answer = no constraint."""
    def col(hint):
        hits = [c for c in row.index if hint in fold(c)]
        return str(row[hits[0]]).strip() if hits else ""

    def number(s):
        m = re.search(r"\d[\d.,]*", s)
        return _num(m.group(0)) if m else None

    g = {"max_price": number(col("kirij")), "min_area": number(col("povrsin")),
         "rooms": None, "rooms_min": False, "pets": "moraju" in fold(col("ljubim"))}
    r = fold(col("broj sob"))
    for stem_, n in WORD_ROOMS.items():
        if stem_ in r:
            g["rooms"] = n
    if "ili vec" in r:
        g["rooms_min"] = True
    return g


# ------------------------------------------------------------------ listings
PETS_YES = re.compile(r"ljubim\w* (?:su )?(?:dozvolj|dobrodosl)|dozvolj\w* (?:su )?(?:i )?(?:kucni )?ljubim|pet friendly")
# Reposted listings dropped in code (the frozen file is never edited). See docs/decisions.md, 2026-12-08.
DUPLICATES_DROPPED = {"55204608"}   # same flat as 55205120 (Vogosca, Kobilja glava, 80 m2)

PETS_NO = re.compile(r"(?:nisu|nije) dozvolj\w* (?:kucni )?ljubim|bez (?:kucnih )?ljubimaca|ljubimci nisu|ne primamo (?:kucne )?ljubim")


def prepare_listings(df: pd.DataFrame) -> pd.DataFrame:
    df = df[~df["listing_id"].astype(str).isin(DUPLICATES_DROPPED)].copy()
    df["price"] = pd.to_numeric(df["price_km"].replace("", None), errors="coerce")
    df["area"] = pd.to_numeric(df["area_m2"].replace("", None), errors="coerce")
    df["rooms_n"] = pd.to_numeric(df["rooms"].replace("", None), errors="coerce")
    df.loc[df["rooms_n"] > 10, "rooms_n"] = float("nan")          # data error (e.g. 60 rooms)
    # If the rooms field is missing or implausible, take the flat type from the title ("Dvosoban stan - ...").
    title_rooms = df["title"].map(lambda t: next((n for w, n in WORD_ROOMS.items() if w in fold(t)), float("nan")))
    df["rooms_n"] = df["rooms_n"].fillna(title_rooms)
    text = (df["title"] + " " + df["features"].str.replace("|", " ") + " " + df["description_anonymized"])
    df["doc"] = text
    ft = text.map(fold)
    df["pets_status"] = "unknown"
    df.loc[ft.str.contains(PETS_YES), "pets_status"] = "yes"
    df.loc[ft.str.contains(PETS_NO), "pets_status"] = "no"
    df["key"] = df["listing_id"].where(df["listing_id"] != "", df["source_url"])
    return df


def check(listing: pd.Series, c: dict) -> tuple[list[str], list[str]]:
    """Return (broken, unverified) constraint names for one listing."""
    broken, unverified = [], []
    if c["max_price"] is not None:
        if pd.isna(listing.price):
            unverified.append("price")
        elif listing.price > c["max_price"]:
            broken.append("price")
    if c["min_area"] is not None:
        if pd.isna(listing.area):
            unverified.append("area")
        elif listing.area < c["min_area"]:
            broken.append("area")
    if c["rooms"] is not None:
        if pd.isna(listing.rooms_n):
            unverified.append("rooms")
        elif (listing.rooms_n < c["rooms"]) if c["rooms_min"] else (listing.rooms_n != c["rooms"]):
            broken.append("rooms")
    if c["pets"]:
        if listing.pets_status == "no":
            broken.append("pets")
        elif listing.pets_status == "unknown":
            unverified.append("pets")
    return broken, unverified


# ------------------------------------------------------------------ ranking
SEED = 2026


def rank(listings: pd.DataFrame, requests: pd.DataFrame, use_stemming: bool = True, k: int = K,
         method: str = "baseline") -> pd.DataFrame:
    """method="baseline": rules + TF-IDF word overlap. method="trivial": rules + fixed random order."""
    import numpy as np
    vec = TfidfVectorizer(analyzer=analyzer(use_stemming))
    X = vec.fit_transform(listings["doc"])
    rows = []
    for _, req in requests.iterrows():
        c = parse_request(req["request_text"])
        if method == "trivial":
            seed = SEED + int(hashlib.sha256(str(req["request_id"]).encode()).hexdigest()[:8], 16) % 10_000
            sims = np.random.default_rng(seed).random(len(listings))
        else:
            sims = cosine_similarity(vec.transform([req["request_text"]]), X).ravel()
        cand = []
        for i, (_, lst) in enumerate(listings.iterrows()):
            broken, unver = check(lst, c)
            if broken:
                continue
            pets_first = 0 if (not c["pets"] or lst.pets_status == "yes") else 1
            cand.append((pets_first, -sims[i], lst.key))
        for r, (_, neg, key) in enumerate(sorted(cand)[:k], 1):
            rows.append({"request_id": req["request_id"], "method": method, "rank": r, "listing_key": key,
                         "score": round(-neg, 4)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ evaluation
def constraint_rates(top: pd.DataFrame, listings: pd.DataFrame, requests: pd.DataFrame) -> pd.DataFrame:
    """Per request: share of top-k that break / cannot verify a page-2 (gold) constraint."""
    by_key = listings.set_index("key")
    out = []
    for _, req in requests.iterrows():
        g = gold_constraints(req)
        t = top[top.request_id == req["request_id"]]
        res = [check(by_key.loc[key], g) for key in t.listing_key]
        n = max(len(res), 1)
        out.append({"request_id": req["request_id"], "returned": len(res),
                    "violation_rate": sum(bool(b) for b, _ in res) / n,
                    "unverified_rate": sum((not b) and bool(u) for b, u in res) / n,
                    "broken": ";".join(sorted({x for b, _ in res for x in b}))})
    return pd.DataFrame(out)


def ndcg_at_k(top: pd.DataFrame, ratings: pd.DataFrame, k: int = K) -> pd.DataFrame:
    """ratings: request_id, listing_key, rater1, rater2 (0-3). Gain = mean of the two raters.
    Ideal DCG uses all judged listings of the request (the pool), so returning fewer than k is not rewarded."""
    ratings = ratings.copy()
    ratings["listing_key"] = ratings["listing_key"].astype(str)
    top = top.assign(listing_key=top["listing_key"].astype(str))
    ratings["gain"] = ratings[["rater1", "rater2"]].astype(float).mean(axis=1)
    gains = ratings.set_index(["request_id", "listing_key"])["gain"]
    out = []
    for rid, t in top.groupby("request_id"):
        t = t.sort_values("rank")
        dcg = sum(gains.get((rid, key), 0.0) / math.log2(r + 1) for r, key in zip(t["rank"], t.listing_key))
        ideal = sorted(ratings.loc[ratings.request_id == rid, "gain"], reverse=True)[:k]
        idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
        out.append({"request_id": rid, "ndcg@5": dcg / idcg if idcg > 0 else 0.0})
    return pd.DataFrame(out)


def must_have_status(pairs: pd.DataFrame, listings: pd.DataFrame, requests: pd.DataFrame) -> pd.Series:
    """For each (request_id, listing_key) row: "" if the listing meets every page-2 must-have the code can check
    (price, area, rooms, pets), otherwise e.g. "broken: price;rooms" or "unverified: pets"."""
    by_key = listings.assign(key=listings["key"].astype(str)).set_index("key")
    gold = {r["request_id"]: gold_constraints(r) for _, r in requests.iterrows()}
    out = []
    for rid, key in zip(pairs["request_id"], pairs["listing_key"].astype(str)):
        broken, unver = check(by_key.loc[key], gold[rid])
        out.append(f"broken: {';'.join(broken)}" if broken else f"unverified: {';'.join(unver)}" if unver else "")
    return pd.Series(out, index=pairs.index)


def apply_must_have_rule(ratings: pd.DataFrame, listings: pd.DataFrame, requests: pd.DataFrame) -> pd.DataFrame:
    """The rating guide's 0-rule, applied in code (decision 2026-12-20 in docs/decisions.md): a listing that breaks
    or cannot be checked against a page-2 must-have gets 0 from both raters, whatever was written in the sheet."""
    ratings = ratings.copy()
    ratings["must_have"] = must_have_status(ratings, listings, requests)
    ratings[["rater1", "rater2"]] = ratings[["rater1", "rater2"]].astype(float)
    ratings.loc[ratings["must_have"] != "", ["rater1", "rater2"]] = 0.0
    return ratings


def rating_sheet(top: pd.DataFrame, listings: pd.DataFrame, requests: pd.DataFrame, seed: int = 2026) -> pd.DataFrame:
    """Pooled top-k lists in random order per request, without system name or rank (raters are blind)."""
    pool = top[["request_id", "listing_key"]].drop_duplicates()
    must = [c for c in requests.columns if any(h in fold(c) for h in ("kirij", "povrsin", "broj sob", "ljubim", "opcin"))]
    pool = pool.merge(requests[["request_id", "request_text"] + must], on="request_id")
    pool = pool.merge(listings[["key", "title", "price_raw", "area_m2", "rooms", "municipality", "neighborhood",
                                "features", "description_anonymized"]], left_on="listing_key", right_on="key")
    pool = pool.drop(columns="key").sample(frac=1, random_state=seed).sort_values("request_id", kind="stable")
    pool["rater1"], pool["rater2"] = "", ""
    # Rows that break or cannot be checked against a must-have are filled with 0 by code; raters skip them.
    pool["must_have"] = must_have_status(pool, listings, requests)
    pool.loc[pool["must_have"] != "", ["rater1", "rater2"]] = "0"
    return pool

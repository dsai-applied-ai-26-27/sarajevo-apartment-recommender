"""Split the request-form responses into a development set and a test set.

Run by the form owner (not by whoever tunes the system), once, before any tuning:

    python scripts/split_requests.py responses_v1.csv responses_v2.csv

Pass one or more CSV exports (form v1 and form v2 are separate Google Forms).

Input:  CSV exports of the Google Form responses (Responses -> three dots -> Download responses (.csv)).
Output: data/requests/dev.csv   - 10 requests; the system builder may read and tune on these
        data/requests/test.csv  - all other requests; nobody who tunes the system reads them
        Both are git-ignored (form answers are never committed).

The split is random but fixed (seed 2026): the same input always gives the same split.
The script prints only counts and hashes, never the request texts, so the person running it
can share the output with the whole team.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

SEED = 2026
N_DEV = 10
REQUEST_COLUMN_HINT = "kakav stan"      # the free-text question
CONSENT_COLUMN_HINT = "saglasnost"      # the consent checkbox
PHONE = re.compile(r"(?<!\d)(?:\+?387[\s/-]?|0)\d{2}[\s/-]?\d{3}[\s/-]?\d{3,4}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def find_column(df: pd.DataFrame, hint: str) -> str | None:
    hits = [c for c in df.columns if hint in c.lower()]
    return hits[0] if hits else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("responses_csv", type=Path, nargs="+")
    ap.add_argument("--out", type=Path, default=Path("data/requests"))
    args = ap.parse_args()

    frames = []
    for i, path in enumerate(args.responses_csv, 1):
        part = pd.read_csv(path, dtype=str, keep_default_na=False)
        req_col = find_column(part, REQUEST_COLUMN_HINT)
        if req_col is None:
            sys.exit(f"{path}: no column containing '{REQUEST_COLUMN_HINT}'. Columns: {list(part.columns)}")
        consent_col = find_column(part, CONSENT_COLUMN_HINT)
        part = part.rename(columns={req_col: "request_text"})
        if consent_col:
            part = part.rename(columns={consent_col: "consent"})
        part["source_file"] = path.name
        frames.append(part)
    df = pd.concat(frames, ignore_index=True).fillna("")
    req_col, consent_col = "request_text", ("consent" if "consent" in df.columns else None)

    n_all = len(df)
    if consent_col:
        df = df[df[consent_col].str.strip() != ""]          # unticked consent -> empty cell
    n_consent = len(df)
    df = df[df[req_col].str.strip().str.len() > 0]
    df = df.drop_duplicates(subset=[req_col])
    n_kept = len(df)

    # Request IDs follow submission order, so they do not depend on the split.
    df = df.reset_index(drop=True)
    df.insert(0, "request_id", [f"R{i:03d}" for i in range(1, len(df) + 1)])
    keep = ["request_id", "request_text"] + [c for c in df.columns
                                             if c not in ("request_id", "request_text", consent_col)
                                             and "timestamp" not in c.lower()
                                             and "vremenska oznaka" not in c.lower()]
    df = df[keep]

    if len(df) <= N_DEV:
        sys.exit(f"Only {len(df)} usable requests; need more than {N_DEV} to have a test set.")

    shuffled = df.sample(frac=1, random_state=SEED)
    dev, test = shuffled.iloc[:N_DEV].sort_values("request_id"), shuffled.iloc[N_DEV:].sort_values("request_id")

    args.out.mkdir(parents=True, exist_ok=True)
    dev_path, test_path = args.out / "dev.csv", args.out / "test.csv"
    dev.to_csv(dev_path, index=False, encoding="utf-8")
    test.to_csv(test_path, index=False, encoding="utf-8")

    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    pii = df["request_text"].str.contains(PHONE) | df["request_text"].str.contains(EMAIL)

    print(f"Responses in file:            {n_all}")
    print(f"With consent ticked:          {n_consent}")
    print(f"Usable (non-empty, unique):   {n_kept}")
    print(f"Phone/e-mail in request text: {int(pii.sum())}  (if > 0, remove them before sharing dev.csv)")
    print(f"Dev:  {len(dev):>3} requests  {', '.join(dev['request_id'])}")
    print(f"Test: {len(test):>3} requests")
    print(f"sha256 dev.csv:  {sha(dev_path)}")
    print(f"sha256 test.csv: {sha(test_path)}")
    print("Send dev.csv to the system builder. Keep test.csv to yourself.")


if __name__ == "__main__":
    main()

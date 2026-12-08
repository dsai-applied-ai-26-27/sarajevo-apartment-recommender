"""Find reposted apartments in the frozen CITY Nekretnine listing set (same flat, new listing ID).

Run once, before the first development run:

    python scripts/check_duplicates.py /path/to/listings.csv

In Colab (Drive mounted, repository cloned):

    !python sarajevo-apartment-recommender/scripts/check_duplicates.py /content/drive/MyDrive/RentalFinder/citynekretnine/listings.csv

Two checks:
1. exact: the same description text after lowercasing, diacritic folding and removing spaces/punctuation;
2. near: the same rooms, area, price and municipality, and TF-IDF similarity of the text >= 0.9.

Prints counts and listing IDs only (no listing text), so the output can go into docs/decisions.md.
The frozen file is never edited; if duplicates are found, they are dropped in code.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from itertools import combinations
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import fold, prepare_listings  # noqa: E402

FROZEN_SHA256 = "9768f1e5c3f5d0a5ab87300820e1b4c1b5a510d337e07706146684acef758fbc"
NEAR = 0.9


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("listings_csv", type=Path)
    ap.add_argument("--no-hash-check", action="store_true", help="only for testing on another file")
    args = ap.parse_args()

    raw = args.listings_csv.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not args.no_hash_check and digest != FROZEN_SHA256:
        sys.exit(f"Not the frozen listing file (sha256 {digest}).")

    df = prepare_listings(pd.read_csv(args.listings_csv, dtype=str, keep_default_na=False)).reset_index(drop=True)
    print(f"{len(df)} listings | sha256 {digest}")

    # 1. exact description match
    norm = df["description_anonymized"].map(lambda t: re.sub(r"[^a-z0-9]", "", fold(t)))
    exact = []
    for _, grp in df[norm.str.len() > 30].groupby(norm[norm.str.len() > 30]):
        if len(grp) > 1:
            exact.append(sorted(grp["key"].astype(str)))
    print(f"\n1. Same description: {len(exact)} group(s)")
    for g in exact:
        print("   ", ", ".join(g))

    # 2. same structured fields + very similar text
    X = TfidfVectorizer().fit_transform(df["doc"].map(fold))
    fields = ["rooms_n", "area", "price", "municipality"]
    exact_pairs = {frozenset(p) for g in exact for p in combinations(g, 2)}
    near = []
    for _, grp in df.dropna(subset=["rooms_n", "area"]).groupby(fields, dropna=False):
        if len(grp) < 2:
            continue
        idx = grp.index.to_list()
        sim = cosine_similarity(X[idx])
        for a, b_ in combinations(range(len(idx)), 2):
            pair = frozenset((str(df.at[idx[a], "key"]), str(df.at[idx[b_], "key"])))
            if sim[a, b_] >= NEAR and pair not in exact_pairs:
                near.append((sorted(pair), round(float(sim[a, b_]), 3)))
    print(f"\n2. Same rooms/area/price/municipality and text similarity >= {NEAR}: {len(near)} pair(s)")
    for pair, s in near:
        print(f"    {pair[0]}, {pair[1]}  (similarity {s})")

    print("\nOpen each pair on the listing page or in the file before deciding; same building and floor"
          " does not always mean the same flat.")


if __name__ == "__main__":
    main()

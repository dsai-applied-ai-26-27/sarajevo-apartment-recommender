# RentalFinder: comparison file, due 14 December 2026

**Team:** RentalFinder. Irfan Hadžić, Tarik Bajrović, Amila Snagić
**Repository:** https://github.com/dsai-applied-ai-26-27/sarajevo-apartment-recommender
**Data mark:** at risk in the Week 9 feedback. Both conditions for "confirmed" are now met:
- Permission text is in the repository: `docs/permissions/city_nekretnine.md` (commit 3948c9f).
- A notebook has opened the real listing file: `notebooks/03_open_city_listings.ipynb` (commit d69aaaf; 434 rows, SHA-256 checked, recorded in `docs/decisions.md`).

---

## Four answers

### 1. Baseline

**What it is.** Word overlap plus hard-constraint rules. Listings that break the request's hard constraints on price, area, rooms or pets are removed, and the rest are ranked by TF-IDF cosine similarity to the request text (lowercase, diacritic folding, Croatian rule-based stemmer). Price, area and rooms are checked exactly from structured fields; pets is read from the listing text. A listing that says pets are not allowed is removed. A listing that does not mention pets is unverified: it is kept but ranked after listings that allow pets, and the raters score it 0. *(Corrected 2026-12-08: pets rule and stemming, to match the code committed before any run; see `docs/decisions.md`.)*

**Why beating it would mean something.** It is what a careful person could build with a keyword search and a filter, and it already respects the hard constraints, so our approach cannot win just by avoiding broken constraints. Any gain in nDCG@5 has to come from what rules cannot do: conditions and preferences written only in the free text, and Bosnian wording. It uses the same frozen listings, the same requests and the same preprocessing as our approach.

A careful person could run it without our model and know what the number means: **yes**

### 2. Split

**Unit we keep together.** One listing (one apartment) in the frozen CITY Nekretnine set.

**Why this unit prevents leakage.** The 434-row file was frozen and its SHA-256 recorded in `docs/decisions.md` before any tuning, and the notebook refuses to run on any other file. Nobody edits it; cleaning happens in code that reads it, so what we tune on and what we test on cannot drift. Reposted apartments (a new listing ID for the same flat) are checked by content before any evaluation with `scripts/check_duplicates.py`; the result is in `docs/decisions.md`.

**Sizes (training / validation / test).** Training: none, there is no trained model. Listings: 434 in the frozen set (406 already rented and used for offline evaluation only, 28 available). One reposted listing is dropped in code, so every method ranks 433 (`docs/decisions.md`, 2026-12-08). Requests from the request form: 10 for development and about 40 held out for the test.

**Where the split is written down.** Listings: `docs/decisions.md` (hash, row count, date) and the hash check in `notebooks/03_open_city_listings.ipynb`. Requests: `scripts/split_requests.py` (fixed seed 2026, 10 development requests, the rest test), written and committed on 6 December before any tuning (commit e4fd7fc); it is run once by the form owner, Amila Snagić, who keeps `test.csv`; only request IDs and a hash of the test file are committed, never request texts.

- [x] The test set is locked. We will not look at it while choosing methods or settings.

### 3. One metric

**Primary metric: nDCG@5**, with graded 0–3 relevance from two raters.

**The mistake it catches.** A relevant listing missing from the top 5, or ranked below weaker ones. A listing that breaks a hard constraint, or whose constraint cannot be verified, is rated 0, so it earns no credit.

**What it does not tell us.** It does not show how many of the five slots break a hard constraint: a list with one broken constraint and four good listings can still score high. Pets is not a field and only 1 of 434 listings mentions it, so for requests that require pets almost every listing is unverified for every system. Prices are asking prices, not contracted rents, and 406 of 434 listings are already rented, so this measures offline ranking, not availability. About 40 test requests give a noisy number, so we report it with a confidence interval.

**Supporting number:** the share of top-5 recommendations that break a hard constraint (violation rate@5). Unverified conditions are reported separately.

### 4. One open risk

**The risk.** The test requests do not exist yet. Request form v2 (with the page of must-have conditions) has to be reviewed and published, and v1 responses have no must-have answers. If we end up with far fewer than the planned 40 usable requests, the comparison with the baseline will be too noisy to support any conclusion.

**What we will do.** Get form v2 reviewed by Tarik Bajrović and publish it. Recruit through faculty student groups and personal networks, and count complete v2 answers every week. If we have fewer than 30 at the closing date, extend once; after that, report with wide confidence intervals and say so.

**Who owns it, and by when.** Amila Snagić (form owner); the form closes on 10 December 2026. Status in part 6 below.

---

## Permission text (CITY Nekretnine d.o.o.)

Received 24 November 2026 by e-mail, granted to Tarik Bajrović on behalf of the team. Signature removed. Full record with the Bosnian original: [`docs/permissions/city_nekretnine.md`](permissions/city_nekretnine.md).

> Dear Tarik,
>
> Thank you for getting in touch. We hereby give you our consent to use the listing texts and prices from our website www.citynekretnine.ba for your project.
>
> I will separately send you a link with the filter for completed rental listings (apartments), where you have all the apartments that were offered and have since been rented.
>
> I would especially like to note that advertised prices in most cases are not the same as the contracted rents. Prices are usually adjusted in negotiations with tenants; for example, an apartment advertised at 850 KM per month is rented long-term for 750 KM or 800 KM per month.

---

---

# Comparison sheet (validation only)

Every number below is on the **validation (dev) requests**. The test requests stay unread; they are scored once, in the report on 4 January.

## 1. Run

- **Who ran it:** [name], [date]
- **What:** `notebooks/04_baseline.ipynb`, *Runtime → Run all* in Colab, first cell to last, no edits.
- **Clean clone:** yes. The first cell deletes any old copy and clones the repository fresh; commit `[hash printed by the notebook]`.
- **Listings:** frozen CITY Nekretnine file, SHA-256 checked in the notebook (434 rows; 433 after the one reposted listing is dropped in code, `docs/decisions.md`).
- **Split file:** yes, the one named in the four answers: `scripts/split_requests.py`, seed 2026. `dev.csv` SHA-256: `[printed by the notebook]`; [n] dev requests. The notebook never reads `test.csv`.
- **Run time:** [s]. **Seed:** 2026.

## 2. Baseline

Word overlap plus hard-constraint rules: constraints are read from the request text, listings that break them are removed, the rest are ranked by TF-IDF similarity to the request.

| | nDCG@5, validation | 95% bootstrap CI | Requests |
|---|---|---|---|
| **Baseline** | [ ] | [ – ] | [n] |
| **Trivial reference:** the same rules, then a fixed random order (seed 2026) | [ ] | [ – ] | [n] |

Supporting number (validation): violation rate@5, baseline [ ], trivial [ ]. Unverified rate@5: baseline [ ], trivial [ ].

## 3. Our approach

**Llama extraction and re-ranking: not run.** Missing piece: the approach is not built yet. There is no extraction or re-ranking code in the repository, so nothing could run on the dev requests. Data is open and the baseline runs; no training is involved. It will run on the same dev requests and the same metric before the 4 January report.

## 4. Comparison

| Method | nDCG@5, validation | 95% bootstrap CI |
|---|---|---|
| Reference (rules + random order) | [ ] | [ – ] |
| Baseline (rules + word overlap) | [ ] | [ – ] |
| Our approach (Llama) | not run | not run |

[One sentence: the approach is not run, so there is no comparison yet. Whether the baseline beats the reference: only if the intervals do not overlap / the difference is larger than the interval.]

## 5. Five errors (validation)

Each id is a dev request and a listing in the frozen set. "Costly" means the mistake nDCG@5 is for: a relevant listing missing from the top 5, or a weak or must-have-breaking listing ranked high.

| # | Validation id | What the baseline did | What the approach did | Why this is the costly mistake |
|---|---|---|---|---|
| 1 | R0__ / listing ____ | | not run | |
| 2 | R0__ / listing ____ | | not run | |
| 3 | R0__ / listing ____ | | not run | |
| 4 | R0__ / listing ____ | | not run | |
| 5 | R0__ / listing ____ | | not run | |

## 6. Open risk

**Still open: too few test requests.** Since 30 November: form v2 with the must-have page was published on 6 December, v1 was closed on [date], and the form closed on 10 December with [n] usable answers ([n] dev, [n] test). [If fewer than 30 test requests: the CI will be wide, so we report nDCG@5 with its interval and per request, and say so.]
**Owner:** Amila Snagić. **Next step and date:** [e.g. final count and per-request table in `docs/` by 21 December].

## 7. Our feedback

[One short paragraph: the change named in the professor's feedback, and what we changed.]
**File changed:** `[path]`

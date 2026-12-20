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

- **Who ran it:** Tarik Bajrović, 13 December 2026.
- **What:** `notebooks/04_baseline.ipynb`, *Runtime → Run all* in Colab, first cell to last, no edits.
- **Clean clone:** yes. The first cell deletes any old copy and clones the repository fresh; commit `b3ee53f`.
- **Listings:** frozen CITY Nekretnine file, SHA-256 checked in the notebook (434 rows; 433 after the one reposted listing is dropped in code, `docs/decisions.md`).
- **Split file:** yes, the one named in the four answers: `scripts/split_requests.py`, seed 2026, run once by Amila Snagić. `dev.csv` SHA-256 `b0b810ab7abc92812e7042d681b288568ddfc5e5e724656a347a82edfbb67615`; 10 dev requests (R004, R009, R011, R012, R015, R016, R022, R023, R024, R028). The notebook never reads `test.csv`.
- **Run time:** 23 s. **Seed:** 2026.
- **Re-run with ratings:** Tarik Bajrović, 20 December 2026, same notebook, *Run all*, fresh clone (commit `ba6dc8c`, no code changes since the first run), with `RentalFinder/results/ratings_dev.csv` on Drive. Run time 29 s. The nDCG@5 numbers from the ratings as written come from this run. The numbers with the must-have 0-rule applied in code (decision 2026-12-20 in `docs/decisions.md`) come from the same notebook after that change: Tarik Bajrović, 20 December 2026, *Run all*, fresh clone (commit `f40d6bf`), run time 52 s.

## 2. Baseline

Word overlap plus hard-constraint rules: constraints are read from the request text, listings that break them are removed, the rest are ranked by TF-IDF similarity to the request.

| | nDCG@5, validation | 95% bootstrap CI | nDCG@5 from ratings as written | Violation rate@5, validation | Unverified rate@5, validation |
|---|---|---|---|---|---|
| **Baseline** | **0.506** | 0.272–0.723 | 0.755 (0.671–0.838) | 0.66 | 0.02 |
| **Trivial reference:** the same rules, then a fixed random order (seed 2026) | **0.120** | 0.000–0.271 | 0.466 (0.343–0.585) | 0.80 | 0.04 |

10 dev requests, top 5 each; every method returned 5 listings for every request. Violation rate@5 is the share of the top 5 that break a must-have from page 2 of the form. The interval is a 95% bootstrap over the 10 requests (2,000 resamples).

**Ratings.** Irfan Hadžić (`rater1`) and Amila Snagić (`rater2`) each scored all 96 pooled listings 0–3 by `docs/rating_guide.md`, separately; gain is the mean of the two. They agree exactly on 35% of rows and differ by more than 1 on 22% (21 of 96); quadratic-weighted Cohen's kappa 0.40, moderate agreement.

**The raters did not always apply the 0-rule.** The guide says a listing that breaks a page-2 must-have, or cannot be checked, is rated 0. Checked in code with the same rules as the violation rate, 72 of the 96 pooled listings break a must-have and 3 cannot be checked, yet Irfan gave them more than 0 in 67% of cases and Amila in 51%. So the ratings as written give credit to listings the person could not take. We kept the rule and now apply it in code (decision 2026-12-20 in `docs/decisions.md`, made before any test request is scored): those listings count as 0, nothing else changes. That is the primary number above; the number from the ratings as written is shown next to it, and the raw ratings file is unchanged. For R004, R011 and R028 no pooled listing meets every must-have, so both methods score 0 there. On the 21 rows that meet every must-have, the raters agree exactly on 48% and differ by more than 1 on 10%.

## 3. Our approach

**Llama extraction and re-ranking: not run.** Missing piece: the approach is not built yet. There is no extraction or re-ranking code in the repository, so nothing could run on the dev requests. Data is open and the baseline runs; no training is involved. It will run on the same 10 dev requests and the same metric before the 4 January report.

## 4. Comparison

| Method | nDCG@5, validation | 95% bootstrap CI |
|---|---|---|
| Reference (rules + random order) | 0.120 | 0.000–0.271 |
| Baseline (rules + word overlap) | 0.506 | 0.272–0.723 |
| Our approach (Llama) | not run | not run |

**Baseline vs reference: the baseline wins on validation.** The paired difference (baseline minus reference, same 10 requests) is +0.386 with a 95% bootstrap interval of 0.165–0.618, which does not include 0; the two intervals in the table only just miss each other (0.272 vs 0.271), so the paired interval is the one we rely on. The result also holds with the ratings as written (+0.289, interval 0.105–0.483; baseline better on 9 of 10 requests) and with either rater's scores alone (baseline 0.720 vs 0.412 for Irfan, 0.706 vs 0.457 for Amila). It is still 10 requests, one run.

Our approach did not run, so there is no approach-versus-baseline result.

**Per request (validation nDCG@5):**

| Request | Baseline | Reference | Baseline, 0-rule applied | Reference, 0-rule applied |
|---|---|---|---|---|
| R004 | 0.68 | 0.49 | 0.00 | 0.00 |
| R009 | 0.75 | 0.57 | 1.00 | 0.00 |
| R011 | 0.51 | 0.70 | 0.00 | 0.00 |
| R012 | 0.67 | 0.59 | 0.60 | 0.26 |
| R015 | 0.80 | 0.75 | 0.80 | 0.75 |
| R016 | 0.99 | 0.18 | 0.43 | 0.00 |
| R022 | 0.63 | 0.55 | 0.54 | 0.00 |
| R023 | 0.85 | 0.41 | 0.69 | 0.19 |
| R024 | 0.95 | 0.19 | 1.00 | 0.00 |
| R028 | 0.72 | 0.23 | 0.00 | 0.00 |

What the run already shows (validation): in 7 of the 10 dev requests the text states no price limit, so the baseline cannot see the budget the person gave on page 2, and 66% of its top-5 slots break a must-have. Reading conditions that are implied or missing from the text is the gap our approach has to close.

## 5. Five errors (validation)

Each id is a dev request and a listing in the frozen set. "Costly" means the mistake nDCG@5 is for: a listing that breaks a must-have ranked high (it is rated 0), or relevant listings missing from the top 5.

| # | Validation id | What the baseline did | What the approach did | Why this is the costly mistake |
|---|---|---|---|---|
| 1 | R004 / 63186557 | Ranked a four-room flat at 800 KM **first**. The request says "pet friendly", which the rules do not catch, and gives no price or rooms in the text. | not run | Page 2 says at most 600 KM, two rooms, pets required. The top slot breaks two must-haves and pets is unverified, so by the guide it is a 0 where nDCG@5 weighs most (the raters gave 2 and 0); all 5 results break the price. |
| 2 | R011 / 71772355 | Ranked a two-room, 54 m² flat first. The text says the flat is for **4 people** near Grbavica; the rules read no room count from that. | not run | Page 2 asks for three rooms and at least 60 m². A flat too small for the household at rank 1 is the miss the person would notice first; 4 of the 5 results break rooms. |
| 3 | R015 / 46791896 | Read "od 50 do 60m2" as **at least 60 m²**. All 5 results are exactly 60 m²; every two-room flat of 50–59 m² was filtered out. | not run | The listing itself fits, but the rule removed listings the person explicitly allowed. Relevant listings missing from the top 5 lower nDCG@5 and no violation rate shows it. |
| 4 | R028 / 56550888 | Ranked a 1,600 KM flat first: the text has no budget, so nothing was filtered on price. | not run | Page 2 says at most 600 KM. A flat at almost three times the budget in the top slot is useless to the person and is a 0 by the guide (the raters gave 1 and 0); 3 of the 5 results break the price. |
| 5 | R024 / 77575569 | Ranked a 900 KM flat third. It treated "po mogućnosti dvosoban" (preferably two rooms) as a hard rule but saw no budget in the text. | not run | Page 2 says at most 500 KM. The baseline enforces a soft wish and misses the real limit; 3 of the 5 results break the price. |

## 6. Open risk

**Still open: too few test requests.** Since 30 November: form v2 with the must-have page was published on 6 December; the form closed with 31 answers, all with consent, all usable, none with a phone number or e-mail. `scripts/split_requests.py` was run once on 13 December: 10 dev, **21 test** (`test.csv` SHA-256 `0263d1192d96abfe5d4d276daa682f73c4c87edcf29d63268923a234b6830c9d`, kept by Amila, unopened; `dev.csv` SHA-256 matches part 1). 21 is below the 30 we aimed for, so the interval on the test set will be wide: in the report we give nDCG@5 with its bootstrap interval and per request, and say so.
**Owner:** Amila Snagić. **Next step and date:** the per-request nDCG@5 table on the dev set is in part 4 (done 20 December 2026).

**Closed, found when scoring:** the raters gave credit to listings that break a must-have (part 2). Decided on 20 December 2026: the rule is applied in code from now on, before any test request is scored (`docs/decisions.md`, `scripts/baseline.py`, `docs/rating_guide.md`).

## 7. Our feedback

There was no written feedback for this file. In class on 14 December the professor said the project is in good shape but the baseline result was still missing: the sheet had violation rates but no nDCG@5, because the ratings were not finished. We finished it. Both raters scored all 96 pooled dev listings, the notebook was re-run with the ratings, and parts 2 and 4 now give validation nDCG@5 with bootstrap intervals for the baseline and the reference (baseline wins). Scoring also showed that the raters gave credit to listings that break a must-have, so the rating guide's 0-rule is now applied in code, decided and committed on 20 December before any test request is scored. Earlier, the Week 9 feedback put the data mark at risk; both conditions are met (see the top of this file).
**Files changed:** `docs/comparison_2026-12-14.md` (parts 1, 2, 4, 6), `scripts/baseline.py` (`apply_must_have_rule`), `notebooks/04_baseline.ipynb` (section 5), `docs/decisions.md` (2026-12-20), `docs/rating_guide.md`.

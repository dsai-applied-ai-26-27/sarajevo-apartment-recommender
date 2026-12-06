# RentalFinder: comparison file, due 14 December 2026

**Team:** RentalFinder. Irfan Hadžić, Tarik Bajrović, Amila Snagić
**Repository:** https://github.com/dsai-applied-ai-26-27/sarajevo-apartment-recommender
**Data mark:** at risk in the Week 9 feedback. Both conditions for "confirmed" are now met:
- Permission text is in the repository: `docs/permissions/city_nekretnine.md` (commit 3948c9f).
- A notebook has opened the real listing file: `notebooks/03_open_city_listings.ipynb` (commit d69aaaf; 434 rows, SHA-256 checked, recorded in `docs/decisions.md`).

---

## Four answers

### 1. Baseline

**What it is.** Word overlap plus hard-constraint rules. Listings that break the request's hard constraints on price, area, rooms or pets are removed, and the rest are ranked by TF-IDF cosine similarity to the request text (lowercase, diacritic folding, Croatian rule-based stemmer; reported with and without stemming). Price, area and rooms are checked exactly from structured fields; pets is read from the listing text, and a listing that does not mention pets is unverified when the request requires pets, so it is excluded.

**Why beating it would mean something.** It is what a careful person could build with a keyword search and a filter, and it already respects the hard constraints, so our approach cannot win just by avoiding broken constraints. Any gain in nDCG@5 has to come from what rules cannot do: conditions and preferences written only in the free text, and Bosnian wording. It uses the same frozen listings, the same requests and the same preprocessing as our approach.

A careful person could run it without our model and know what the number means: **yes**

### 2. Split

**Unit we keep together.** One listing (one apartment) in the frozen CITY Nekretnine set.

**Why this unit prevents leakage.** The 434-row file was frozen and its SHA-256 recorded in `docs/decisions.md` before any tuning, and the notebook refuses to run on any other file. Nobody edits it; cleaning happens in code that reads it, so what we tune on and what we test on cannot drift. Reposted apartments (a new listing ID for the same flat) are checked by content before any evaluation; this check is still to do.

**Sizes (training / validation / test).** Training: none, there is no trained model. Listings: 434 in the frozen set (406 already rented and used for offline evaluation only, 28 available). Requests from the request form: 10 for development and about 40 held out for the test.

**Where the split is written down.** Listings: `docs/decisions.md` (hash, row count, date) and the hash check in `notebooks/03_open_city_listings.ipynb`. Requests: **[fill in: planned file or notebook, with fixed seed]**, written before any tuning; only request IDs and a hash of the test file are committed, never request texts.

- [x] The test set is locked. We will not look at it while choosing methods or settings.

### 3. One metric

**Primary metric: nDCG@5**, with graded 0–3 relevance from two raters.

**The mistake it catches.** A relevant listing missing from the top 5, or ranked below weaker ones. A listing that breaks a hard constraint, or whose constraint cannot be verified, is rated 0, so it earns no credit.

**What it does not tell us.** It does not show how many of the five slots break a hard constraint: a list with one broken constraint and four good listings can still score high. Pets is not a field and only 1 of 434 listings mentions it, so for requests that require pets almost every listing is unverified for every system. Prices are asking prices, not contracted rents, and 406 of 434 listings are already rented, so this measures offline ranking, not availability. About 40 test requests give a noisy number, so we report it with a confidence interval.

**Supporting number:** the share of top-5 recommendations that break a hard constraint (violation rate@5). Unverified conditions are reported separately.

### 4. One open risk

**The risk.** The test requests do not exist yet. Request form v2 (with the page of must-have conditions) has to be reviewed and published, and v1 responses have no must-have answers. If we end up with far fewer than the planned 40 usable requests, the comparison with the baseline will be too noisy to support any conclusion.

**What we will do.** Get form v2 reviewed by Tarik Bajrović and publish it. Recruit through faculty student groups and personal networks, and count complete v2 answers every week. If we have fewer than 30 at the closing date, extend once; after that, report with wide confidence intervals and say so.

**Who owns it, and by when.** **[fill in: name]**; form closes **[fill in: date]**.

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

## Comparison

An error is a hard constraint broken, or a relevant listing missing from the top 5.

| Method | Errors in the top 5 | nDCG@5 | Notes |
|---|---|---|---|
| Baseline (word overlap plus hard-constraint rules) | **[fill in after the run]** | **[fill in]** | Required. Notebook: **[fill in, e.g. `notebooks/04_baseline.ipynb`]** |
| Approach (Llama extraction and re-ranking) | not run | not run | |

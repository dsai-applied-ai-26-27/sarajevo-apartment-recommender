## 2026-11-30 — Data source decision

**Decision:** We selected option 3: an alternative Bosnian source
with written permission for use in the course project.
CITY Nekretnine is our primary source. Doma.ba is a planned
secondary source.

### Primary source: CITY Nekretnine

The director gave us written permission to use listing texts
and prices, including archived listings of already-rented apartments.

The website contains approximately 430 long-term apartment rental
listings in Sarajevo, including approximately 405 already-rented
listings. These are preliminary counts and will be verified after
collection, filtering and deduplication.

We collect public listing pages at a rate of one page every
three seconds. We remove agent names, phone numbers and email
addresses. We do not store photographs.

The agency noted that advertised prices are usually higher than
contracted rents. We will therefore treat prices as asking prices,
not confirmed transaction prices.

Archived listings will be labelled and used for offline evaluation.
They will not be presented as currently available apartments.

### Secondary source: Doma.ba

Doma.ba agreed to provide a CSV/JSON export of Sarajevo rental
apartment listings. We have received the export and it contains around 50 listings.

It excludes advertiser information, contacts, exact addresses
and photographs. The conditions are:
- use only for this academic project;
- no public release or sharing with third parties;
- deletion after the course;
- attribution to Doma.ba.

Permission for professor access and possible research publication
has been requested but is not yet confirmed.

If received and suitable, this dataset will support an additional
evaluation on a different source. Listings overlapping with CITY
Nekretnine will be identified and excluded from the independent
evaluation set.

### Why we chose this option

This option preserves the project's focus on real Sarajevo rental
listings and written Bosnian requests. It removes our dependency
on OLX permission. UCI remains a development backup rather than
the planned primary evaluation dataset.

### Data management and status

Listing data will not be committed to the organisation repository.
The data directory is git-ignored. Permission records and
source-specific conditions are documented separately.

CITY Nekretnine permission is confirmed. Final dataset size and
quality will be reported after collection and inspection.
Doma.ba delivery is pending.

### Request form

The request form was published on 2026-11-30.
Form link: [[Link to form](https://docs.google.com/forms/d/e/1FAIpQLSd2m4VkWiGGZHWo0EPFp0cyGtn1SMvpr84ZYMefllTLF_z6fA/viewform?usp=dialog)]

Test requests will be kept separate and unread by the team
members developing and tuning the system. The consent text and form privacy settings were reviewed by
Tarik Bajrović on 2026-11-30.

## 2026-12-05 — CITY Nekretnine listing set collected and frozen

Collected with `notebooks/02_collect_citynekretnine.ipynb` (public listing pages from the
site's sitemap, one request every 3 seconds, no photos, contacts removed).
Permission: `docs/permissions/city_nekretnine.md`.

- Rows: 434 long-term rental apartment listings (406 already rented, 28 available)
- Collected on: 2026-12-05
- SHA-256 of `listings.csv`: `9768f1e5c3f5d0a5ab87300820e1b4c1b5a510d337e07706146684acef758fbc`
- Phone numbers / e-mails left in text: 0 / 0
- Stored outside the repository; opened and checked in `notebooks/03_open_city_listings.ipynb`.

From now on nobody edits this file. Any cleaning happens in code that reads it.

## 2026-12-06 — Request form version 2

Version 2 of the request form was published on 2026-12-06 at the same link as version 1.

Changes from version 1:
- The consent text names possible publication of aggregated results and says answers cannot be withdrawn after sending.
- A new page 2 asks for the respondent's own must-have conditions (budget, area, rooms, pets, part of the city).
- The form contains no example request.

Version 1 responses stay valid; they have no page 2 and are marked `form_v1` in the response sheet.

The consent text and privacy settings of version 2 were reviewed by Tarik Bajrović on Dec 6th 2026

## 2026-12-08 — Four answers corrected to match the committed baseline (pets, stemming)

Written before any run on the development requests.

The four answers said that a listing that does not mention pets is excluded when the request
requires pets. The baseline code committed on 6 December (`scripts/baseline.py`, commit a9e6ff0)
does something different, and we keep the code:

- a listing that says pets are **not** allowed is removed (broken constraint);
- a listing that does **not mention** pets is kept, but ranked after listings that allow pets
  (unverified, not broken);
- the raters score such a listing 0 (`docs/rating_guide.md`), so it earns no nDCG credit.

Reason: only 1 of 434 listings mentions pets, so excluding unverified listings would leave almost
every pet request with an empty top 5 for every method. The metric is unchanged (nDCG@5), and the
unverified rate@5 is reported next to it.

The four answers also said the baseline is "reported with and without stemming". The notebook runs
it with stemming only, and a no-stemming run would return listings the raters have not scored, so
we report the baseline with stemming only. The four answers in `docs/comparison_2026-12-14.md`
now say both things.

## 2026-12-08 — Duplicate (reposted) listings check

Run with `scripts/check_duplicates.py` on the frozen file (hash matched, 434 rows) on 2026-12-08,
before the first development run. Each pair was then compared field by field.

- Pairs with the same description: 0
- Pairs with the same rooms, area, price and municipality and text similarity >= 0.9: 3
  - 54519981 / 66610604 (studio, Marijin Dvor): the first listing says the agency rents **two** studios
    in the building; build years and features differ. Two flats, both kept.
  - 67647794 / 70278726 (Sarajevo Tower): 17th floor vs 16th floor. Two flats, both kept.
  - 55204608 / 55205120 (Vogošća, Kobilja glava, 80 m², 1st floor): same street, floor, size and price,
    IDs posted almost together; the second adds balcony and intercom. Treated as one flat posted twice.
- Decision: 55204608 is dropped in code (`DUPLICATES_DROPPED` in `scripts/baseline.py`). The frozen file
  is unchanged; every method sees **433 listings**.

## 2026-12-20 — The must-have 0-rule is applied in code

Written after the development ratings were in, and **before any test request is scored**.

The rating guide says a listing that breaks a page-2 must-have, or cannot be checked against one,
is rated 0. In the development ratings (`ratings_dev.csv`, 96 rows) 75 rows break or cannot be checked
against a must-have, yet Irfan gave them more than 0 in about two thirds of cases and Amila in about half.
nDCG@5 then gives credit to listings the person could not take, which is the mistake our metric is
meant to catch, and the two raters disagreed most on exactly these rows.

Decision (team, 20 December 2026):

- The rule stays as written in `docs/rating_guide.md`; we do not change it to fit the ratings.
- From now on **code applies it**: `apply_must_have_rule` in `scripts/baseline.py` sets both ratings
  to 0 for every listing that breaks or cannot be checked against price, area, rooms or pets (same check
  as violation rate@5). `rating_sheet` fills those rows with 0 and a `must_have` note, so raters only
  score listings that pass. Part of the city is still judged by the raters.
- nDCG@5 with the rule applied is the primary number, for the development set now and for the test
  set in the 4 January report. The number from the ratings exactly as written is printed next to it.
- The raw development ratings are kept unchanged on Drive.

Effect on validation (dev) nDCG@5: baseline 0.755 → 0.506, reference 0.466 → 0.120. The baseline
beats the reference under both. Notebook `notebooks/04_baseline.ipynb` prints both numbers.


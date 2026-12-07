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

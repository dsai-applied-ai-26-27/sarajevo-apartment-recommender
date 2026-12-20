# Rating guide — relevance of a listing for a request

**Raters:** Irfan Hadžić and Amila Snagić (they do not build or tune the system).
**Sheet:** `rating_sheet_dev.csv` on the team Drive (never in this repository).
Each row is one request and one listing. Rows are shuffled and do not say which method returned the listing.

## How to rate

**Since 20 December 2026:** rows whose listing breaks or cannot be checked against a must-have on price,
area, rooms or pets are already filled with **0** by code, and the `must_have` column says why
(e.g. `broken: price`). Skip those rows. Rate only the empty ones. (Decision in `docs/decisions.md`, 2026-12-20.)

1. Read the request text and the must-have columns (rent, area, rooms, pets, part of the city) from page 2 of the form.
2. Read the listing: title, price, area, rooms, location, features, description.
3. Each rater works in **their own copy** of the sheet and writes one number, 0–3, per row in their column (`rater1` = Irfan, `rater2` = Amila).
4. Rate **alone**. Do not discuss rows with the other rater and do not look at their copy.

## The scale

| Rating | Meaning | Example |
|---|---|---|
| **3** | Fits every must-have and most of what the person says matters. They would very likely contact the agency. | Asks for a furnished two-room flat in Centar up to 800 KM with a balcony; listing: furnished two-room flat, Centar, 750 KM, balcony. |
| **2** | Fits every must-have; misses one thing the person wants, or is a bit off on location. | Same request; listing has no balcony, or is in Novo Sarajevo close to Centar. |
| **1** | Fits every must-have but matches little else the person wants. | Same request; listing is unfurnished, far from the wanted area, no balcony. |
| **0** | Breaks a must-have, **or a must-have cannot be checked** from the listing, or the listing is irrelevant. | Price 900 KM when the maximum is 800; three rooms when two are required; the person needs pets allowed and the listing does not say. |

## Rules for unclear cases

- **Must-haves** are the page-2 answers. If page 2 is empty, use what the request text clearly states as a condition ("najviše", "obavezno", "moram", "do 700 KM").
- **Pets:** if pets must be allowed and the listing does not mention pets, rate **0** (cannot be checked). Only 1 of 434 listings mentions pets.
- **Price:** listing prices are asking prices; judge them as written.
- **Already rented** listings are rated as if they were available (we evaluate ranking, not availability).
- If a listing's details contradict each other (e.g. "nenamješten" and "namješten"), use the title and structured fields first, and add a note.
- Not sure between two ratings: choose the lower one and write a short note in a `note` column.

After both have finished, copy Amila's `rater2` column into Irfan's copy (rows are in the same order) and save it as `ratings_dev.csv` in `RentalFinder/results/` on Drive.

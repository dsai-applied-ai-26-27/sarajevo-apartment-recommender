# Consent and privacy review — request form

- **Reviewer:** Tarik Bajrović
- **Form built by:** Amila Snagić (form owner)
- **Version reviewed:** form v2 (changes recorded by the form owner in `docs/decisions.md`)
- **Date:** 6 December 2026
- **Form link:** https://docs.google.com/forms/d/e/1FAIpQLSdX9EkCzyL5ODHEuXzN_UDtxsdLZsHSObofoRjsuykLaHZdgQ/viewform

Version 1 of the form was reviewed on 30 November 2026 (see `docs/decisions.md`).
This file records the review of version 2. The reviewer opened the public link as a respondent,
went through both pages without submitting, and checked the settings in the form editor.

## Checklist

| # | What was checked | Result |
|---|---|---|
| 1 | Form opens without signing in to Google | **Fixed during review.** The form was not yet published, so the link asked for sign-in. After *Publish* with *Responder view: Anyone with the link*, it opens without sign-in. |
| 2 | Access is not restricted to the ETF domain | OK — "Anyone with the link"; *Restrict to Faculty of Electrical Engineering Sarajevo* left off. |
| 3 | E-mail addresses are not collected | OK — *Collect email addresses: Do not collect*. |
| 4 | Responders do not get a copy (would need e-mail) | OK — Off. |
| 5 | *Limit to 1 response* is off (it forces sign-in) | OK — Off. |
| 6 | *Allow response editing* is off | OK — Off. |
| 7 | Description says the survey is anonymous, voluntary, and asks not to enter name, e-mail, phone, exact address or other personal data | OK. |
| 8 | Consent is a required checkbox and comes before any question | OK. |
| 9 | Consent covers development, evaluation and possible publication of aggregated results | OK — matches the professor's plan to publish course projects. |
| 10 | Consent says answers cannot be withdrawn after sending, and why | OK. |
| 11 | Page 2 (must-have conditions) is shown only after the free-text request, and all its questions are optional | OK. |
| 12 | Number fields reject non-numbers | OK — rent and area both show "Mora biti broj veći od 0". |
| 13 | No example request that respondents could copy | OK. |
| 14 | Who can see responses | **Change needed.** All three team members are editors and can see every response, including test requests. |
| 15 | Spelling in what respondents see | **Change needed** (list below). |

## Required changes

1. **Remove Tarik Bajrović as editor** after this review. Tarik builds and tunes the baseline, so he must not be able
   to read test requests. Only the form owner keeps access to all responses; the split into development and test
   requests is done by the owner with `scripts/split_requests.py`, and Tarik receives only the 10 development requests.
2. **Fix spelling** (title and questions are shown to every respondent):
   - title: "kako bi ste opisali stan koji trazite?" → "Kako biste opisali stan koji tražite?"
   - "Kakav stan trazite?" → "Kakav stan tražite?"
   - "Elektrotehnickom" → "Elektrotehničkom"; "pronaci" → "pronaći"
   - "Najmanja površina (m^2)" → "Najmanja površina (m²)"
   - "Kucni ljubimci" → "Kućni ljubimci"; "cetverosoban ili veci" → "četverosoban ili veći"
   - "Opcina/dio grada" → "Općina / dio grada"; "Vogošca" → "Vogošća"
   - "Da li ovaj opis odgovara starnoj potrebi?" → "stvarnoj potrebi"; "zamišlien" → "zamišljen"
3. Rename the form file in Google Drive from "Untitled form" to the form title.

None of these changes affects the meaning of the consent or the questions, so responses received before the
fixes stay valid.

## Follow-up check (6 December 2026)

The reviewer opened the public link again after the form owner's fixes:
- Change 2 (spelling): **done** — title, description, both pages and all options now spelled correctly.
- Change 1 (Tarik removed as editor): **done** — confirmed by the form owner; Tarik no longer has editor access.
- Change 3 (form name in Drive): cosmetic, left to the form owner.

## Result

Consent text and privacy settings are acceptable. All required changes affecting respondents or access are done, and the form may collect responses.

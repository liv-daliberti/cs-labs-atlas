# University of Colorado Boulder (cuboulder), stage 1: sources and captures

Date: 2026-12-11. Branch `agent/cuboulder-s1` (not landed). Gate 0 pass; gate 1 (overlay, `gate1_on_coverage.py`): `roster_years_open` 0, `roster_years_partial` 1 (2018), `edition_dated_halves` 2025H2, `profile_evidence_halves` 2018H1 (1 of 129), 2018H2 (2 of 129), 2019H1 (2 of 129). Gate JSON: `scratch/onboard44-s1-1210/cuboulder-gate1.json`.

## Departments and slots
- CS (College of Engineering and Applied Science), coverage full. ECEE, ATLAS, Information Science and Applied Mathematics are affiliated units (no slots).
- Slots: `CS faculty and staff directory` (three Drupal 7 URL eras, one format), `CS emeritus faculty`, `CS catalog faculty (undergraduate page)` (edition-dated).

## URL eras, formats, fixtures (tests/test_cuboulder_listing_formats.py, tests/test_cuboulder_profile_format.py)
Stage 0's URL (`/cs/faculty-staff-directory`) is only the 2020-12 to 2024-08 era. The CS site is the Web Express Drupal site: Drupal 7 until 2024-08, Drupal 10 by 2025-01-17.
| Era | URL | Format |
| --- | --- | --- |
| 2016-01 to 2017-02 | www.colorado.edu/cs/our-people (one table of all groups) | cuboulder_cs_people_table |
| 2017-03 to 2020-12 | www.colorado.edu/cs/faculty (tables by group; later the news page) | cuboulder_cs_people_table |
| 2020-12 to 2024-08 | www.colorado.edu/cs/faculty-staff-directory | cuboulder_cs_people_table |
| 2020-10 to 2024 | /cs/our-people/emeritus-faculty | cuboulder_cs_people_table |
| 2024-12 to 2026-06 (+ live 2026-12) | catalog.colorado.edu undergraduate CS page, Faculty tab, edition printed ('Download PDF of the 2024-25 Catalog') | cuboulder_catalog_faculty |
- From 2025 the directory is a browser-built list over `/cs/jsonapi/node/ucb_person` (50 per page). Its four whole-list pages are archived for 20260713 and 20261007, but the stored-text extractor flattens JSON keys so no verifiable quote exists; those slots were dropped (the format `cuboulder_cs_jsonapi` stays with its fixture). The rendered live directory could not be stored: `js_render_capture` marked it a challenge (false match on the search form's recaptcha `api.js`, logged as a tool issue), which blocked www.colorado.edu in the store; the host is `wayback-only` in the charter by coordinator ruling.
- The department's legacy site www.cs.colorado.edu is one frozen copy (single CDX digest for /people/, bytitle.html, byname.html, /site/people/, /department/directory/, 2016-2019; lacks 2014-2019 hires): not used.
- Robots (D-0141): www.colorado.edu live, a single `User-agent: *` group of Drupal defaults, none names our crawler; catalog.colorado.edu live and archived (20190102, 20210428, 20260108) name only `*` (live disallows /archive/, never read). Delay 2 s.
- No `is_paged` capture.

## Chain and runs
Capture chain 32824697-32824702 (plan complete); catalog slot planned later by `plan_fetch.py` (3 catalog captures); profile evidence jobs 32826430 (52 of 120 requests used, 8 people tried; Wayback about one request a minute); js render 32826007 (challenge, see above).

## Rows (overlay `listing_rows.py`: rows / distinct names per year)
2016 186/101, 2017 131/95, 2018 3/2 (profile evidence only), 2019 108/105, 2020 239/128, 2021 304/159, 2022 318/176, 2023 345/186, 2024 437/243 (includes the catalog), 2025 218/124, 2026 229/123 (catalog capture plus 114 live names). Distinct names overall: 326.

## Half-years
- Covered by a roster capture: 2016H1-2017H2, 2019H2-2024H2 (main directory).
- Edition-dated: 2025H2 (2025-26 edition, capture 20260310). Catalog captures: 2025H1 (20250323, 2024-25), 2026H1 (20260310). 2026H2: live catalog page 2026-12-11, 114 names (reviewed/live-listing-sources.json).
- PARTIAL (profile evidence, not a roster): 2018H1 (1 of 129), 2018H2 (2 of 129), 2019H1 (2 of 129). Also UNRESOLVED as full rosters, ladder log in the charter's `listing_gaps` (2018, 2019).
- UNRESOLVED, emeritus faculty only: 2017-03 to 2020-09, 2021H1, 2024H1, 2025 and 2026 (listing_gaps 2020, 2021, 2024, 2025, 2026).

## New reviewed files
`hierarchy/cuboulder/reviewed/live-listing-sources.json`.

## Owner questions
1. Founding years: none proposed.
2. The 2018 and 2019H1 gap cannot be closed from the archive (the site was barely crawled; CU's catalog begins 2019-08). Recommend a labelled partial; a roster for those halves would need a non-Wayback dated publication (a department annual report PDF), which discovery did not find.

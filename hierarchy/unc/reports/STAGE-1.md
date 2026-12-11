# UNC Chapel Hill: Stage 1 (sources and captures)

Gate (overlay run 2026-12-10): stage 0 pass, stage 1 pass, `roster_years_open` 8 (all SDS, 2016-2023). Row counts are as `listing_rows.py` produces them: duplicates across the undergraduate and graduate slots are per-slot observations and are merged downstream.

## Departments and slots
All four department hosts name our crawler in robots.txt (groups `User-agent: anthropic-ai` and `User-agent: ClaudeBot`, `Disallow: /`; D-0141). They stay `use = "none"` for every year, live and archived. Their archived 2016, 2020 and 2024 robots.txt files do not name our crawler (cs, sils; stat-or has no 2024 capture; sdis has none), but the owner ruled on 2026-12-10 that the live bar holds for archived pages. No page of cs, stat-or, sils, sdis or renci was requested, only robots.txt. Other UNC hosts (college, oira, provost, registrar, facultygov, datascience) carry the same two named groups and are barred too.

Roster source (owner-approved 2026-12-10): the UNC Academic Catalog, catalog.unc.edu (CourseLeaf), through Wayback captures only (`use = "wayback-only"`). Its live robots has a generic `*` group only; archived robots for 2016, 2020 and 2024 do not name us. `/archives/`, `/courseleaf/` and the other disallowed paths were never read. One catalog edition per academic year, published June 1; each department page has a `#facultytextcontainer` with one heading per printed rank.

| dept | slots (format `unc_catalog_faculty`) | eras |
|---|---|---|
| CS | CS catalog undergraduate, CS catalog graduate | `/undergraduate/departments/computer-science/`, `/graduate/schools-departments/computer-science/`, 2016-2026 |
| STOR | STOR catalog undergraduate, STOR catalog graduate | `.../statistics-operations-research/` (both), 2016-2026 |
| SILS | SILS catalog undergraduate 2016-2020; SILS catalog graduate 2021-2026 | `/undergraduate/schools-college/information-library-science/` to 2020-12-31; `/graduate/schools-departments/information-library-science/` 2021-01-01 to 2026-05-31, then `/graduate/schools-departments/data-information-sciences/` from 2026-06-01 |
| SDS | SDS catalog undergraduate | `/undergraduate/schools-college/data-science-society/` 2022 to 2026-05-31, then `/undergraduate/schools-college/data-information-sciences/` |

- The ug and grad lists of one department largely agree (STOR: equal but for 1-3 spelling variants or extra names; CS: 13-25 differing names each way, mostly spelling). Each department's ug and grad slots are two single-slot `listing_groups`, so a half-year counts as covered when either page has a capture.
- **Combined 2026H2 page (flag, coordinator-accepted):** the 2026-27 catalog merged SILS and SDS into one School of Data and Information Sciences page, `/data-information-sciences/`. Its faculty list holds both schools' people. SILS reads the graduate copy and SDS the undergraduate copy, so SILS and SDS share the same 2026H2 roster.
- **SILS adjunct scope note:** adjuncts are listed only from 2021, because the 2016-2020 undergraduate page lists no adjuncts. The graduate page (adds an "Adjunct Faculty" list) is planned only from 2021 to save fetches; ladder faculty 2016-2020 are complete from the undergraduate page, so those halves count as covered.
- SDS graduate page: faculty tab is empty, not planned.
- SDS 2016-2021 are before the School's founding (the 2024-06-19 catalog page says "founded in 2022"; capture sha in the captures DB, slot "SDS catalog undergraduate"). This is evidence for the owner's founded-year review; no `founded_year` is written in the charter.

## Format
`unc_catalog_faculty` in tools/listing_formats.py, tests in tests/test_unc_listing_formats.py (fixtures cut from stored captures of 2016-2024). Rank headings are kept as printed; section numbers, research areas and adjunct affiliations are dropped; nothing contact-related is read. Three body shapes: comma lists, bold name lines with distinctions, graduate lines with section numbers. Fixes after the first fetches: bold-name lines on graduate pages, role parentheses ("Paul Jones (Director, ibiblio)."), zero-width spaces. 3 entries (one page typo in 3 captures) have no verbatim quote and are dropped.

## Captures and rows
Chain 1: 32815161-66 (85 captures planned, all six hit the 59-minute limit; about 15 min per fetch). Chain 2: 32821923-27 (32821923 did the work in 44 minutes; the others found nothing left). `plan_fetch --check`: 0 unplanned slot-halves. 101 catalog captures parsed.

| dept | rows | people | per year (distinct people) |
|---|---|---|---|
| CS | 2916 | 158 | 2016 90, 2017 92, 2018 93, 2019 102, 2020 88, 2021 86, 2022 101, 2023 92, 2024 102, 2025 104, 2026 106 |
| STOR | 1447 | 64 | 40, 42, 41, 43, 38, 41, 43, 41, 42, 46, 49 |
| SILS | 661 | 140 | 2016 27, 2017 30, 2018 27, 2019 31, 2020 28, 2021 71, 2022 73, 2023 25, 2024 31, 2025 37, 2026 73 (2021, 2022 and 2026 include adjuncts and the merged page) |
| SDS | 209 | 70 | 2024 24, 2025 37, 2026 68 |
Total 5233 rows; 3616 distinct dept/year/half/name keys.

## Open half-years (never accepted)
Ladder log for all: step 1 prefix CDX (no-slash variants, all status codes) over 2020H1 for the six CS/STOR/SILS pages and 2021H2 for both SILS pages found no other copy; step 2 other hosts (college, oira, provost, registrar, facultygov, datascience) are barred by named groups, sds.unc.edu and ir.unc.edu are unreachable, `/archives/` is disallowed; steps 3-5 below.
- **2020H1 (CS, STOR, SILS), SILS 2021H2 and SILS 2023H1: closed by edition-dating (2026-12-11).** The slot setting `edition = {regex = '(\d{4})-(\d{4})\s+Copyright', covers = "academic_year"}` reads the footer label of each catalog capture (tested on the stored 2019H2, 2022H1 and 2022H2 captures: 2019-2020, 2021-2022, 2022-2023). Gate 1 lists `edition_dated_halves`: CS 2020H1; STOR 2020H1; SILS 2020H1, 2021H2 and 2023H1 (plus slot-level halves a sibling slot already covered). The edition's list is the department roster as in the neighbouring halves, so these are covered, not partial. Row counts: 6377 rows (1144 edition-extended), people CS 158, STOR 64, SILS 140, SDS 70.
- **SDS 2022H2-2023H2: needs a new source.** The first undergraduate capture is 2024-06-19 (edition 2024-25); the 2023-08 graduate capture has an empty faculty tab; dated publications on other hosts are barred. SDS 2016-2022H1 are pre-founding (owner review above).

## Reviewed files and owner questions
No new reviewed files. Owner questions: (1) SDS founded-year evidence; (2) SILS and SDS sharing the 2026H2 page; (3) whether the 2016-2020 SILS adjunct gap should be closed with extra grad-page fetches (recommend no).

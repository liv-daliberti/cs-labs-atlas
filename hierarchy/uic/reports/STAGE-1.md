# University of Illinois Chicago: stage 1 (sources and captures), 2026-12-10

Task UIC-S1-1210, branch agent/uic-s1. Scope D-0135. No census, no stage 2.

## Departments and slots
- CS (College of Engineering), coverage full: one slot, "CS faculty" (kind main). ECE, MSCS, IDS and BHIS are `[[affiliated_units]]` and get no slots (stage 2).

## URL eras, formats, fixtures
| era | URL | format | evidence |
|---|---|---|---|
| 2016-2018 | cs.uic.edu/faculty/ | uic_cs_profile_teaser | no archived capture (see gaps) |
| 2019-2026 | cs.uic.edu/faculty-staff/faculty/ | uic_cs_profile_teaser | exact-URL CDX: 39 200 captures 2019-01-08..2026-10-22, every half-year 2019H1..2026H1 |

- One WordPress site throughout (the stage-0 URL was right for 2019 on; the faculty-staff path first appears 2019-01-08). No move to engineering.uic.edu was seen.
- Format `uic_cs_profile_teaser` (appended to tools/listing_formats.py): one `article.profile-teaser` per person; `span._name` prints "Last, First" (kept as quote_name), `span._academic-title`, `div._department`; the phone/e-mail block is never read. Samples parse to 54 (2019-07), 63 (2022-05), 77 (2024-06), 86 (2025-07) entries. Fixtures in tests/test_uic_listing_formats.py are cut from the 2019, 2022 and 2025 captures.
- 2019-07 on the page is a single page with no pager. The first 2019 captures (2019-01) are page 1 of a paged directory: 10 people, pager links /faculty-staff/faculty/2..6 with class `page-numbers` (not recognised by `is_paged`).

## Captures
- Chain 32812553..32812558 (scratch/onboard44-s1-1210/uic-chain.txt). Link 1 completed in 44 min, "uic unplanned slot-halves: 0"; links 2-6 were no-ops. Every half-year 2019H1..2026H2 is planned ok; 2016-2018 are nocapture.
- The reCAPTCHA settings string in the 2024 and 2025 pages triggered the sampler's challenge check ("pending" in discover_listings); the planner stored and used both captures normally.

## Rows and people (CS, distinct names per capture year)
| year | rows | people |
|---|---|---|
| 2019 | 69 | 59 |
| 2020 | 123 | 63 |
| 2021 | 126 | 67 |
| 2022 | 130 | 70 |
| 2023 | 132 | 66 |
| 2024 | 158 | 81 |
| 2025 | 179 | 95 |
| 2026 | 179 | 93 |
1096 rows, 111 distinct people. Rows per half: 2019H1 10 (partial), 2019H2 59, 2020 60-63, 2022 63-67, 2024 77-81, 2025 88-91, 2026 89-90.

## Open years and search record
- 2016, 2017, 2018: no roster. The 2016-11-20 homepage links www.cs.uic.edu/faculty/, /by-faculty/, /staff/. Exact and prefix CDX (all statuses) of cs.uic.edu/faculty with and without the slash, /by-faculty/, /people/, engineering.uic.edu/computer-science/: nothing before 2019-01 (/faculty/ has only 2019 301/302 stubs and 200s from 2019-01). Legacy TWiki: prefix CDX of cs.uic.edu/bin/view returns 8019 rows (2016-2019), but the department site topics (Main/Faculty, Main/WebHome, Main/AdjunctFaculty, ...) have only 2018-06-17 301 captures with no body; the 200 captures are lab and course wikis (Advis, AES, ECE, Jakob, Ziebart ...), not a department roster. Recorded in the charter's `listing_gaps`.
- 2019H1: partial. The capture (2019-01-22) is page 1 of 6; a 200 of page 2 exists (2019-01-10), pages 3-6 were not searched. 2019H2 is a complete list, so the year has a roster source. Recorded in `listing_gaps`.

## Parse notes
- Title printed as "Asisstant Professor" (Peihan Miao, 4 rows 2020-2022): kept as printed.
- 16 rows have no department line (Adam Koehler, Diana Diaz, Rigel Gjomemo, Zoa Katok); 28 rows print "Computer Science" instead of "Department of Computer Science"; 8 rows (Michael E. Papka) print an Argonne National Laboratory line as department.
- Lecturers, Clinical, Research, Visiting, Distinguished and emeritus/In Memoriam ranks are on the page; one Dean row. Ranks are for stage 2 to classify.

## Gate
`atlas stage-gate uic 0 1`: stage 0 pass; stage 1 pass (departments 1, reviewed_gap_years 4, roster_years_open 3, has_roster_source true).

## New reviewed files
None.

## Owner questions
1. 2016-2018 CS faculty rosters are not archived anywhere found; recommend leaving them open (no waiver) and not seeking another source for those years.
2. 2019H1 is a partial page; recommend leaving it open (2019H2 covers the year).

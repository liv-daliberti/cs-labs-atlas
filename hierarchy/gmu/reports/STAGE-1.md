# George Mason University (gmu) stage 1 - 2026-12-10 (claude-gmu-s1-1210, task GMU-S1-1210)

## Departments and slots
Computer Science (full) only; ECE, IST, CYSE, STAT, CDS are affiliated units (stage 2). CDS has no listing URL (cds.gmu.edu redirects to a 404); owner accepted deferring it to stage 2.
Slots: CS faculty, CS emeriti, CS adjunct, CS affiliate. All use the dispatch format `gmu_cs_any`.

## URL eras, evidence and formats (Wayback exact-URL CDX, 2026-12-10)
| era | URL | evidence | format |
|---|---|---|---|
| 2016 H1-H2 | cs.gmu.edu/faculty/ | linked in the 2016 /nav.html capture; 7 captures 20160117-20160901 | gmu_cs_legacy_faculty |
| 2016H2-2025 | cs.gmu.edu/directory/ | linked in the 2020 and 2024 homepages; 43 captures 20161002-20250821; one page for Faculty, Adjunct, Affiliated, Emeritus (Staff and Postdocs dropped) | gmu_cs_directory |
| 2026 | cs.gmu.edu/people/faculty (+ emeriti, adjunct, affiliate pages) | Drupal site, captures from 20260124 | gmu_cs_profiles, _adjunct_blocks, _emeriti_list |
Fixtures: tests/test_gmu_listing_formats.py (real excerpts, contacts stripped). Stage 0's "Volgenau School until 2022" is not confirmed by archives (the 2020-05 homepage still links volgenau.gmu.edu); charter text unchanged.

## Chain
Jobs 32808162-32808167 (gmu-chain.txt). Link 1 timed out at 59 min and resumed; link 2 finished with 0 unplanned slot-halves; the rest were no-ops. `plan_fetch --check`: 0 unplanned.

## Rows (listing_rows: 1834 rows, 181 distinct people)
Distinct people per year (CS, all groups): 2016 57, 2017 56, 2018 57, 2019 63, 2020 79, 2021 108, 2022 122, 2023 131, 2024 141, 2025 138, 2026 125.
Rows by capture (CS faculty slot): 53-56 in 2016-17, 57 (2018H2), 63 (2019H2), 66-75 (2020), 74/106 (2021), 110/119 (2022), 127/130 (2023), 134/137 (2024), 135/132 (2025). 2026H1: 79 distinct from 8 merged `?page=0..7` pages (10 each, last 9); adjunct 21, emeriti 12, affiliate 18 (2 pages).
Checks: the 2021-22 /directory/ captures are complete, not "load more" truncated (the Adjunct section simply first appears in 2021H2, 18 people; Faculty 60 to 70 rises smoothly). Page merging confirmed for the paged 2026 slots.

## Open years (listing_gaps in the charter; no waivers)
- 2018H1 and 2019H1: no 200 capture of /directory/ in those half-years (so 2018 and 2019 have H2 only).
- Adjuncts: no list archived before 2021H2 (2016-2021H1 cover Faculty, Affiliated and Emeritus only).
- 2026H2: no capture of people/faculty or emeriti after 2026-06; affiliate page 2 not archived in H2.
The gate counts none of these as open roster years (roster_years_open 0), but they stay reported.

## Gate
`bin/atlas stage-gate gmu 0 1`: stage 0 pass, stage 1 pass (1 department, 7 reviewed gap years).

## New reviewed files
None. No live supplement or rendered roster was needed.

## Owner questions
1. Whether to fill 2018H1/2019H1 and 2026H2 from live pages (only 2026H2 is reachable). Recommendation: no; keep open.

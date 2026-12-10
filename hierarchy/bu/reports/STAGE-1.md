# Boston University (bu) stage 1 - 2026-12-10 (claude-bu-s1-1210, task BU-S1-1210)

## Departments and slots
Computer Science (full, slot "CS faculty", format `bu_profile_list`) and the Faculty of Computing & Data Sciences (full, slot "CDS faculty", format `bu_cds_any`).
ECE, MET and Hariri stay `[[affiliated_units]]` (stage 2). The CDS faculty-staff-directory (2025-, `?num=N` pager, 128 results incl. staff/students/fellows) is not a slot; owner accepted dropping it.

## URL eras, evidence and formats (Wayback exact-URL CDX, 2026-12-10)
| slot | era | URL | evidence | format |
|---|---|---|---|---|
| CS | 2016-2025-03 | www.bu.edu/cs/people/faculty/ | linked in the 2016 capture nav; 73 captures 20160106-20250209, none 2023H2 | bu_profile_list |
| CS | 2025-04- | www.bu.edu/cs/about/people/faculty/ | 8 captures 20250407-20261104 | bu_profile_list |
| CDS | 2020 | www.bu.edu/cds-faculty/founding-members/ | linked from the 2020-05 homepage; names only | bu_cds_founders |
| CDS | 2021-2022-10 | www.bu.edu/cds-faculty/people/faculty/ | linked from the 2021-06 homepage; captures 2021-02..2021-11 | bu_profile_list |
| CDS | 2022-11- | www.bu.edu/cds-faculty/culture-community/faculty/ | linked in the 2023-03 page; 15 captures 20221128-20261118 | bu_profile_list |
Stage 0 claims corrected: cs.bu.edu/people/faculty/ has no 200 capture and cs.bu.edu only redirects to www.bu.edu/cs/; the CS roster was at /cs/people/faculty/ from 2016, not /cs/about/ ("2020+"); CDS's first archived page is 2020-04-22 ("founded 2019" not evidenced).
Fixtures: tests/test_bu_listing_formats.py (8 tests, 8 real captures). No paged slots.

## Chain
Jobs 32810452-32810457 (bu-chain.txt). Link 1 timed out at 59 min and resumed; link 2 finished in 32 min with 0 unplanned slot-halves; later links no-ops. `plan_fetch --check`: 0 unplanned. No unusable captures, no `paged_listing`.

## Rows (listing_rows: 1949 rows; 115 distinct CS people, 77 CDS)
Distinct people per year, CS: 2016 40, 2017 54, 2018 51, 2019 59, 2020 65, 2021 72, 2022 73, 2023 72, 2024 88, 2025 87, 2026 90 (all groups, incl. Affiliated Faculty, Lecturers, Adjunct, Emeritus from 2025).
CDS: 2020 30 (founding members, names only), 2021 41, 2022 46, 2023 47, 2024 60, 2025 66, 2026 69.

## Open years (listing_gaps in the charter; no waivers)
- CS 2023H2: no archived 200 capture of the roster URL (with or without slash).
- CDS 2016-2019: unit not yet in existence / no archived site before 2020-04-22.
- CDS 2020H2, 2022H1, 2023H2: no roster capture in those half-years.
Gate reports roster_years_open 4 (CDS 2016-2019); CS none.

## Gate
`bin/atlas stage-gate bu 0 1`: stage 0 pass, stage 1 pass (2 departments, 8 reviewed gap years).

## New reviewed files
None; no live supplement or rendered roster.

## Owner questions
1. CDS 2020 founding-members titles: the page has none; rows carry the page heading "Founding Members" as title (membership evidence only; stage 2 decides rank). Accepted.
2. CDS faculty include members of 23 other departments (title lines like "Professor of Mathematics & Statistics"); stage 2 may want a home-unit filter for CDS-only people. Recommendation: use the CDS slot as the unit-level source and let the CS-related rule place them.

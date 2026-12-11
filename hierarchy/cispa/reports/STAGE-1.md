# CISPA stage 1 (CISPA-S1-1210, 2026-12-11)

Gate: `stage-gate cispa 0 1` passes (0 open); roster_years_open 2 (2017, 2018 as the gate counts them), roster_years_partial 0.

## Department and slot
One department, CISPA (full), one slot "People" with four URL eras, format `cispa_people_any` (dispatches to the three era formats in tools/listing_formats.py; fixtures in tests/test_cispa_listing_formats.py, cut from real captures; none of the pages is paged).

| era | URL | evidence | format | entries (sample) |
|---|---|---|---|---|
| 2016H1 | cispa.saarland/about_cispa/faculty/ | link in the 2016 homepage; 2 captures (2016-01-28, 2016-03-10) | cispa_faculty_wp2016 | 32 |
| 2019H1-2020H1 | cispa.saarland/people/gallery/ | link in the 2018-08 homepage; 8 captures 2019-03..2020-05 | cispa_gallery_2019 | 19 (2019), 24-27 (2020) |
| 2020H2-2025H1 | cispa.de/en/people | link in the 2020 saarland pages; 34 captures | cispa_faculty_cards | 21 (2020-08), 39 (2024) |
| 2025H2- | cispa.de/en/about/people | 11 captures 2025-07..2026-11 | cispa_faculty_cards | 40 (2025-07) |

The people-database page (cispa.saarland/people/database/, 2019-2020) lists everyone with no rank or section (396 and 538 names): not a roster, not used. The 2026 live capture of cispa.de/en/about/people is in the live supplement (`People live H2`).

## Changing faculty definition (note for stage 2)
The 2016 page lists 32 "CISPA Faculty" drawn from Saarland University CS and Law, MPI-INF, MPI-SWS and DFKI. From 2019 the pages list CISPA's own faculty (14 in the 2019 gallery, plus 5 research group leaders; 21 in 2020-08; 39-41 in 2024-25; 46-53 in 2026). Counts across eras are therefore not comparable. Titles on the 2019+ pages are the section heading "Faculty" (the cards carry none); ranks are decided at stage 2 (coordinator ruling).

## Chain and rows
Capture chain jobs 32833387-32833392 (afterany, 59 min each); `plan_fetch.py cispa --check`: 0 unplanned slot-halves. `listing_rows.py cispa`: 611 archived rows + 51 live rows, 98 distinct people. Distinct names per half (archived): 2016H1 32; 2019 19/19; 2020 24/21; 2021 22/30; 2022 31/35; 2023 34/38; 2024 39/40; 2025 41/41; 2026 46/53.

## Open half-years: 2016H2, 2017H1, 2017H2, 2018H1, 2018H2 = UNRESOLVED (never accepted)
Ladder log:
1. Same page, other copies: exact-URL CDX of cispa.saarland/about_cispa/faculty/ (http, https, with and without slash) has 2016H1 only. cispa.saarland/ and www.cispa.saarland/ are archived in 2016H1 and from 2018-08 only (19 captures each). No 200 capture: /about_cispa/people/, /people/, /about/people/, /people/faculty/, /people/gallery (no slash). cispa.uni-saarland.de/ and www.cispa.uni-saarland.de/: no capture.
2. Other pages: prefix CDX cispa.saarland/about_cispa/ holds only the faculty page; prefix cispa.saarland/people/ holds 1 capture before 2019 (one student profile, 2018-08) and 555 in 2019. The 2018-08-04 homepage links /people/gallery/ and /people/database/, not archived before 2019-03.
3. Dated publications: no annual report or faculty list for 2016H2-2018 found on the live or archived cispa.de pages checked; cispa.de/en/about lists no report archive. The 2017-12-13 founding notice names only the director.
4. No feed or API behind the pages.
5. Profile evidence: CISPA profile pages are not archived before 2019, so tools/profile_evidence.py has nothing to find (not run); faculty personal pages are on uni-saarland.de and MPI hosts outside the charter.
Needs an owner host entry: cispa.uni-saarland.de (pre-2018 domain; no archived capture found by exact CDX, but its subtree was not prefix-queried; it is under the charter's excluded uni-saarland.de).

## Robots (D-0141)
cispa.de: live robots `User-agent: * / Disallow:` (allows all), no group names our crawler. cispa.saarland: live robots answers 308 to cispa.de; exact-URL CDX of https://cispa.saarland/robots.txt has no 200 capture (variant queries http:// and www timed out and were not retried), so no archived robots.txt naming our crawler exists to read for 2016/2019/2020. publications.cispa.de: robots probe still unreadable (re-checked 2026-12-11, status -1); the host stays wayback-only and was not used.

## New reviewed files
None (no live supplement manifest; the live H2 2026 row set comes from the stage-0 live capture).

## Owner questions
1. Founding: scratch/onboard44-s1-1210/cispa_founding_proposal.json (coordinator ruled: no founded_year; unit existed in 2016, 2017 is a legal-form change).
2. Host entry for cispa.uni-saarland.de to search 2016H2-2018H1 (recommendation: only if a prefix CDX shows roster pages there).

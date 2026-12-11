# CISPA stage 1 (CISPA-S1-1210, 2026-12-11)

Gate: `stage-gate cispa 0 1` passes (0 open); roster_years_open 0, roster_years_partial 2 on the overlay run (2017H2 and 2018H2 dated evidence); 2016H2, 2017H1, 2018H1 remain nocapture in coverage.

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

## Open half-years (never accepted)
Open and UNRESOLVED: 2016H2, 2017H1, 2018H1. PARTIAL (1 name each, reviewed dated evidence): 2017H2, 2018H2.
Ladder log (2026-12-11, second pass):
1. Same page, other copies: exact-URL CDX (scheme-free) of cispa.saarland/about_cispa/faculty/ has 2016H1 only (2016-01-28, 2016-03-10). cispa.saarland/ and www.cispa.saarland/ are archived in 2016H1 and from 2018-08 only. No 200 capture: /about_cispa/people/, /people/, /about/people/, /people/faculty/, /people/gallery (no slash). cispa.uni-saarland.de/ and www.cispa.uni-saarland.de/: no capture. /people/gallery/ and /people/database/ start 2019-03.
2. Other pages: prefix CDX cispa.saarland/about_cispa/ holds only the faculty page; prefix cispa.saarland/people/ holds 1 capture before 2019 (a student profile, 2018-08) and 555 in 2019.
3. Dated publications (PDF search, prefix CDX with mimetype filter): cispa.saarland/wp-content/uploads/ 2016-2019: 1 file (2015 MongoDB documentation); cispa.saarland/ 2016-2018: that file plus `files/2018/PM_CISPA_.pdf` (capture 2018-12-09), a Helmholtz press release dated "Berlin, 14.09.2018" on the admission of CISPA to the Helmholtz Association as of 1 January 2019; cispa.de 2016-2019: no PDF capture. No annual report or brochure was found. The press release names only the director; with the founding notice on the 2018-08-04 homepage ("On December 13, 2017 ... Michael Backes (Founding Director of the CISPA - Helmholtz-Zentrum (i.G.))") it is entered in hierarchy/cispa/reviewed/dated-evidence.json: 1 name (Michael Backes) for 2018H2 and 1 for 2017H2 = PARTIAL, not a roster. The press release also verifies the Helmholtz date (admission effective 2019-01-01).
   Saarland Informatics Campus (sic.saarland, saarland-informatics-campus.de): live robots.txt reads fail (status -1, unreadable) so the hosts are not read live; the Wayback prefix CDX with a "cispa" filter over saarland-informatics-campus.de/ (2016-2018) answered 504 repeatedly (about 50 minutes) and was abandoned, the sic.saarland query was not reached: NOT SEARCHED. Helmholtz press material: the only Helmholtz item found is the PDF above (a CISPA-hosted copy); helmholtz.de is in the charter's excluded_hosts and needs an owner host entry to search further.
4. No feed or API behind the pages.
5. Profile evidence: CISPA profile pages are not archived before 2019 (1 capture in 2018H2, a non-faculty person), so tools/profile_evidence.py has nothing to find (not run); faculty personal pages are on uni-saarland.de and MPI hosts outside the charter.
Needs an owner host entry: cispa.uni-saarland.de (pre-2018 domain; no archived capture found by exact CDX, subtree not prefix-queried), helmholtz.de, and a working route to the SIC hosts.

## Robots (D-0141)
- cispa.de: live robots `User-agent: * / Disallow:` (allows all), no group names our crawler.
- cispa.saarland: live `school_web live https://cispa.saarland/robots.txt` answers "disallowed" (robots row status 308, empty body, a permanent redirect to cispa.de: unreadable by the gate's rule, so no live reads of cispa.saarland; its pages are read from Wayback only, per charter). Scheme-free CDX of cispa.saarland/robots.txt and www.cispa.saarland/robots.txt (2016-2026, status 200) both returned a successful empty answer (`[]`, fetched 2026-12-11): no robots.txt was ever archived with status 200 for the years used (2016, 2019-2020), so there is nothing that names our crawler. The cispa.de robots covers 2020-08 on.
- publications.cispa.de: robots probe still unreadable (status -1, 2026-12-11); wayback-only, not used.
- sic.saarland, saarland-informatics-campus.de: live robots unreadable (status -1); not used.

## New reviewed files
hierarchy/cispa/reviewed/dated-evidence.json (2 sources, 1 name each, 2017H2 and 2018H2). live-listing-sources.json already existed (stage 0).

## Owner questions
1. Founding: scratch/onboard44-s1-1210/cispa_founding_proposal.json (coordinator ruled: no founded_year; unit existed in 2016, 2017 is a legal-form change).
2. Host entry for cispa.uni-saarland.de to search 2016H2-2018H1 (recommendation: only if a prefix CDX shows roster pages there).

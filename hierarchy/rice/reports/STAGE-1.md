# Rice University: stage 1 (sources and captures), 2026-12-10

Department: COMP (Computer Science, George R. Brown School of Engineering and Computing). ECE, STAT, CMOR and KKI are affiliated units: no slots.

## Slots and URL eras (stage 0's "csweb.rice.edu/people/faculty 2016-2026" was wrong)
Slots: "CS faculty" (main), "CS joint" (courtesy), "CS adjunct" (adjunct); two listing_groups (2021-22 all three; 2023 faculty + adjunct).
| era | URL | CMS | format | evidence |
|---|---|---|---|---|
| 2016-17 | cs.rice.edu/people/faculty | Ektron | rice_cs_ektron | exact CDX 2016H1-2017H2 |
| 2018 | none | - | - | no 200 capture of any roster URL |
| 2019-2020H2 | cs.rice.edu/faculty | Drupal 7 | rice_cs_drupal7 | CDX 2019-02..2020-08 |
| 2021H2-2023H2 | profiles.rice.edu/jsonapi/node/profile?... (Faculty+Computer Science, CS - Joint, CS - Adjunct) | Drupal 8 page filled from JSON:API | rice_cs_profiles | archived feeds 2021-12, 2022-02/03, 2023-08 only |
| 2026H2 | csweb.rice.edu/people/faculty rendered DOM | Drupal 8 + JS | rice_cs_rendered | reviewed live source, Slurm job 32813995 |
All slots name the dispatch format `rice_cs_any`. Fixtures: tests/test_rice_listing_formats.py (6 tests, cut from stored captures; contact fields stripped). Paged: none (feeds are limit 48 / unlimited; the 2023 core feed has exactly 48 and no next link).
Shared file touched: listings/scripts/json_people.py gets `rice_profile_blocks` (node--profile JSON:API: name + field_title) and one dispatch branch, so stored feed text yields name/title blocks for quotes.
CS adjunct has min_entries = 1 (2022H1 feed has 4 adjuncts).

## Chain and rows
Chain 32813549..32813554 (link 1 completed in 47 min, "unplanned slot-halves: 0"); render job 32813995. Rows 602 + 68 live = 670; distinct people per year (rows.json): 2016 47, 2017 57, 2019 53, 2020 57, 2021 63, 2022 62, 2023 53, 2026 live 68 (46 faculty, 12 joint, 7 adjunct, 3 emeritus). Distinct people over all years: 113.
Groups behave as intended: 2023 is covered by faculty + adjunct (joint feed not archived); noted as a gap.

## Gap-closing pass (owner 2026-12-10: no accepted gaps)
Before: open half-years 2018 (2), 2020H1, 2021H1, 2022H2, 2023H1, 2024 (2), 2025 (2), 2026H1, plus 2023 joint faculty (all of 2016-2026 otherwise covered).
Ladder steps: (1) other copies of the roster URL: exact CDX of cs.rice.edu, www, /people, /faculty, /profiles/faculty, csweb.rice.edu/faculty (2017-12 and 2019 only) and /people (16 captures, landing page, 2016H2, 2019-2021H1, 2024-25: no roster) found nothing for 2018. (4) profiles.rice.edu feed: the prefix CDX is complete; only 2021-12..2022-03 and 2023-08 CS feeds exist. (3) General Announcements: **ga.rice.edu/programs-study/departments-programs/engineering/computer-science/** (CourseLeaf catalog, one edition per academic year, edition printed in the page: 2017-2018 ... 2026-2027). Exact CDX: 61 captures, 2017H2-2026H2. New slot "CS catalog" (main), format `rice_ga_catalog` (h2 / `<p><strong>` rank headings, names split at <br>, postdocs and research scientists dropped, quote = name + heading), fixtures in tests/test_rice_listing_formats.py. 19 half-year captures taken by chain 32814269..72 (link 1-2 did the work; evidence date = capture date, edition printed in the page). 0 unplanned slot-halves.
After: every half-year 2017H2-2026H2 has a roster source. Quality of the catalog source (compared with the department page / feed in the same half-year):
- 2017-2018, 2019-2020 editions: about 80-90% of the department page's names (misses part-time lecturers and some research scientists).
- 2021H1-2024H1: the catalog list was not updated between the 2019-20 and 2023-24 editions (identical 45 names), so it holds only 26-27 of 43-48 core names (misses all new hires and lecturers). These halves are **PARTIAL**, not complete: 2021H1, 2022H2, 2023H1, 2024H1 (2021H2 and 2022H1 are covered by the archived feed, 2023H2 core by the feed).
- 2024H2-2026: the catalog list is current (64 names; the 2026H2 capture has 68 = live rendered page); treated as covered.
- 2023 joint faculty: the catalog's "Professors, Joint Appointments" headings list them (14 in 2024H2); partial for 2023.
- 2018 (both halves) and 2020H1: catalog only, PARTIAL.
Live past editions are barred (ga.rice.edu robots `*` disallows /archive/), so no live source was used; the archived robots 2017-2026 (6 samples) name only `*`.
Still PARTIAL (ledger in the charter's listing_gaps, each with method): 2018, 2020H1, 2021H1, 2022H2, 2023H1, 2024H1. Nothing is UNRESOLVED (every half-year has a source). Step 5 (per-person profile pages, to add the missing hires) was not run: the missing names are lecturers and new hires whose profile pages are not dated within these halves in the archive.

## Robots (D-0141)
No robots.txt names our crawler. Archived cs.rice.edu 2016, 2017, 2019, 2020 (`*` only; 2019-20 Crawl-delay 10, Drupal paths incl. /profiles/, never read); profiles.rice.edu 2021-2023 (`*` only); csweb.rice.edu 2021 and 2024 (`*` only). Live csweb: allowed, delay 2 s. The live render loads the page's own profiles.rice.edu feed in the browser (host robots `*` only, /jsonapi not disallowed); no direct fetch of profiles.rice.edu was made.

## Hosts
Added cs.rice.edu, profiles.rice.edu and ga.rice.edu (wayback-only). ECE host still unreachable (no slots).

## Owner questions
1. The catalog roster is stale for 2021H1-2024H1 (see above). Recommend: accept as partial with the recorded method, or authorize a per-person profile search (step 5) for the 20 or so missing names.

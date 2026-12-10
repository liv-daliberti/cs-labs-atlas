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

## Open years (listing_gaps in the charter)
2018 (none), 2020H1, 2021H1, 2022H2, 2023H1 (and 2023 joint), 2024, 2025, 2026H1: no archived roster. Search: profiles.rice.edu prefix CDX (all query variants, 2016-2026), cs/csweb.rice.edu people/faculty/profiles URLs, csweb.rice.edu/faculty. The 2022-2026 csweb and cs.rice.edu pages are shells (roster built in the browser from the feed, which is not archived).

## Robots (D-0141)
No robots.txt names our crawler. Archived cs.rice.edu 2016, 2017, 2019, 2020 (`*` only; 2019-20 Crawl-delay 10, Drupal paths incl. /profiles/, never read); profiles.rice.edu 2021-2023 (`*` only); csweb.rice.edu 2021 and 2024 (`*` only). Live csweb: allowed, delay 2 s. The live render loads the page's own profiles.rice.edu feed in the browser (host robots `*` only, /jsonapi not disallowed); no direct fetch of profiles.rice.edu was made.

## Hosts
Added cs.rice.edu and profiles.rice.edu (wayback-only). ECE host still unreachable (no slots).

## Owner questions
1. Accept 2018, 2020H1, 2021H1, 2022H2, 2023H1, 2024-2026H1 as open (no archived roster)? Recommend yes; no alternative department-level source exists, and per-person profile pages are not a roster.
2. 2023 CS joint faculty are absent (feed not archived). Recommend leaving as is.

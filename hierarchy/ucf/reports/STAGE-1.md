# UCF stage 1 (sources and captures), task UCF-S1-1210, 2026-12-10/11

Gate 0 and gate 1 pass: roster_years_open 0, roster_years_partial 0, reviewed_gap_years 0.

## Department and slots
Department of Computer Science (full) is the only department slot. ECE, Statistics and Data Science, IST, IEMS, CREOL, NSTC and FSEC stay affiliated (stage 2).
Stage 0's "combined EECS era to about 2018" was wrong: the split of the former Department of Electrical Engineering and Computer Science into CS and ECE predates the
window. www.eecs.ucf.edu capture 20160523 reads "The former UCF Department of Electrical Engineering and Computer Science is now two departments", and
www.cs.ucf.edu/people/index.php on 20160604 is already the CS department's own roster. The EECS slot was removed (www.eecs.ucf.edu/faculty has no 200 capture);
the unused wayback-only host stays in the charter (coordinator ruling). No founding falls in 2016-2026; no founded_year and no proposal (coordinator ruling: CS is one continuous department).

## URL eras (exact-URL CDX, 200 captures), formats, fixtures
| slot | url | slot window | captures | format |
|---|---|---|---|---|
| CS faculty (people/index.php) | www.cs.ucf.edu/people/index.php | 20160101-20191130 | 44, 20160106..20191111 | ucf_cs_any (old cards) |
| CS faculty (all-faculty) | www.cs.ucf.edu/people/all-faculty/ | 20191201-20250531 | 43, 20191201..20250501 | ucf_cs_any (WordPress list) |
| CS faculty (faculty-directory) | www.cs.ucf.edu/faculty-directory/ | 20250601-20261231 | 11, 20250612..20261202 | ucf_cs_any (Elementor gallery) |

Formats (appended to tools/listing_formats.py): ucf_cs_old_cards, ucf_cs_wp_people, ucf_cs_filter_gallery, dispatcher ucf_cs_any. Fixtures in tests/test_ucf_listing_formats.py,
cut from stored captures 20160604, 20210621, 20260608. Full-page parses: 64 (2016-06), 87 (2018-06), 87 (2021-06), 120 (2024-06), 94 (2026-06). No slot is paged.
Not slotted: people/rank.php and people/research.php (same roster, other views, to 2019), people/faculty/ (2022-25 subset of all-faculty), faculty-by-research-area/.
The 2026 gallery carries sections (faculty, affiliated, emeritus) in `division`; the 2024 all-faculty page includes joint faculty.

## Captures
Chain 32833102-32833107 (afterany); finished 2026-12-11 19:23 UTC. plan_fetch --check: 0 unplanned slot-halves. listing_rows: 24 captures, 2122 rows, 333 distinct people.

## Rows and distinct people per year (CS)
| year | rows | people |
|---|---|---|
| 2016 | 129 | 65 |
| 2017 | 138 | 73 |
| 2018 | 174 | 91 |
| 2019 | 277 | 169 |
| 2020 | 169 | 89 |
| 2021 | 176 | 90 |
| 2022 | 208 | 112 |
| 2023 | 213 | 111 |
| 2024 | 239 | 123 |
| 2025 | 233 | 182 |
| 2026 | 166 | 104 |
2019 and 2025 are higher because two eras meet in those years (different page scopes: the 2019 index.php plus the all-faculty page that includes joint faculty; the 2025 all-faculty page plus the 2026 gallery with affiliated and emeritus sections).

## Open half-years
None: every half-year 2016H1-2026H2 has a roster capture, so the no-accepted-gaps ladder was not needed.

## Archived robots.txt (D-0141), www.cs.ucf.edu
One archived capture per year read through the project kit: 20160103181810, 20170104214342, 20180108022427, 20190101190031, 20200105165649, 20210109092822,
20220206155803, 20230103164130, 20240101222003, 20250120100659, 20260101063857 (all HTTP 200). None names ClaudeBot, anthropic-ai, Claude-Web, Claude-User, Claude-SearchBot
or the project's tokens; no Crawl-delay. Disallows: 2016 /courses/; 2017-2019 /courses/ and /owncloud/; 2020-2025 /wp-admin/; 2026 empty. No listing path is disallowed.
Live robots for the host were allowed at stage 0 (hierarchy/ucf/hosts.json). No other Wayback host is relied on.

## New reviewed files
None.

## Owner questions
None open (EECS-split date answered by the coordinator).

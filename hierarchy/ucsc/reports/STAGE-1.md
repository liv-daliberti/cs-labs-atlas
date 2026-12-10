# UC Santa Cruz (ucsc): stage 1 report, 2026-12-10 (task UCSC-S1-1210)

Gate: `atlas stage-gate ucsc 0 1` passes (stage 1: 1 department, 4 reviewed gap years, `roster_years_open` 0).

## Departments and slots
One department, CSE (full). Stage 0's roster URL (engineering.ucsc.edu people page) is right only from 2021-09; before that the Baskin School site was soe.ucsc.edu, and until 2017 Computer Science and Computer Engineering were separate departments. The engineering `/people/` page was a leadership hub with no roster until about 2022-10; the roster then lived at `/faculty`.

| slot | URL era | format |
|---|---|---|
| CSE faculty (Baskin) | soe.ucsc.edu/departments/computer-science/people/faculty (to 2018-12-12); .../computer-science-engineering/people/faculty (2018-12-13 to 2021-09-22); engineering.ucsc.edu/.../computer-science-and-engineering/faculty (to 2022-10-01); .../people/ (from 2022-10-02) | `ucsc_cse_any` |
| CE faculty (Baskin, predecessor) | soe.ucsc.edu/departments/computer-engineering/people/faculty (2016-2018; owner accepted) | `ucsc_cse_any` |
| CSE faculty (school directory) | soe.ucsc.edu/people/faculty (2016 to 2021-09; all departments, reduced to Computer Science / Computer Engineering titles) | `ucsc_soe_schoolwide_cse` |

Formats: Drupal 7/8 `ul#soe-people-directory-list` (name link, title list items only; e-mail, phone, room, interests dropped) and WordPress cards (`h2#faculty`, `div.section-item.h-card`, `Title` row). Fixtures in `tests/test_ucsc_listing_formats.py` (5 tests, excerpts of stored captures with contact replaced). Entries per era sample: CS 2016/2017 37/36, CE 34/34, CSE 2019/2020 57/60, engineering /faculty 2022 64, cards 2025/2026 80/81. No pager markup on these pages.

## Chain
Jobs 32811182-32811187 (first chain; link 1 timed out and resumed, link 2 completed, unplanned 0), then 32812414, 32812415 after the truncation fix below. `plan_fetch.py ucsc --check`: unplanned 0.

## Rows and distinct people (listing_rows: 1,670 rows, 193 distinct names)
| year | H1 | H2 | distinct |
|---|---|---|---|
| 2016 | school list 67 | CS 37, CE 34, school 67 | 74 |
| 2017 | open | CS 36, CE 34, school 62 | 71 |
| 2018 | open | CSE 59, school 60 | 63 |
| 2019 | 59 | 56 | 65 |
| 2020 | open | 60 | 64 |
| 2021 | 62 | 65 | 71 |
| 2022 | 64 | 65 | 66 |
| 2023 | open | 70 | 70 |
| 2024 | 73 | 76 | 114 |
| 2025 | 80 | 82 | 85 |
| 2026 | 81 | 79 | 84 |

2024's 114 distinct names are name-form changes, not new people: 2024H2 lists full legal names ("Alexander Lee Wolf", "Daniel Juon Fremont") where H1 has "Alexander Wolf", "Daniel Fremont" (35 of 2024H1's names recur in 2025H1 versus 76 of 2024H2's). Stage 2 must merge them.

## Robots, soe.ucsc.edu (D-0141)
Live robots.txt is unreachable from the cluster (hosts.json `probe_result` disallowed, status -1), so the host stays wayback-only. Archived robots.txt read through the project kit (`wb.cdx` + `fetch_capture`): 2016-01-01, 2017-01-02, 2018-01-01, 2019-01-04, 2020-02-08 and 2021-02-23. Each has one group, `User-agent: *`, `Crawl-delay: 10`, and the Drupal default disallows (/includes/, /misc/, /modules/, /profiles/, /scripts/, /themes/, install and admin paths, /search/, /user/...). No group names ClaudeBot, anthropic-ai, Claude-Web, Claude-User, Claude-SearchBot, HomogenizingScienceResearch, faculty-listing-archival-research or any other AI crawler, and nothing disallows /people or /departments. The 2020 and 2021 captures (exact-URL CDX, 2021 filtered to status 200) are the same 2,189-byte file as 2017-2019. engineering.ucsc.edu live robots: allowed, Crawl-delay 30 (stage 0).

## 2023-2024 engineering /people/ captures: truncated at the source
The stored bodies are exactly 1,048,576 bytes with no closing `</html>` for 2023-03-25, 2023-10-02 and 2024-10-03 (ends mid-alphabet, 43-47 of about 70 people). The pipeline is not the cause: 2025 and 2026 captures of the same page decompress to 1.9 MB intact, and nothing in `school_web.py`, `wb.py` or `discover_listings.py` caps at 1 MiB. The archived record itself is cut (the CDX compressed length for the cut captures, about 420-510 KB, is far below the 700-930 KB of the complete ones). Fix: `ucsc_baskin_cards` returns nothing when the body has no `</html>`; `replan.py ucsc "CSE faculty (Baskin)" ok` then `run_school.sh`. The planner moved to complete captures: 2023H2 2023-09-10 (70 people), 2024H2 2024-10-05 (76). 2023H1 has no other 200 capture, so it is a recorded gap. 2024H1 (2024-03-09, 73) was already complete.

## Pre-2021H1 coverage: school-wide list against department pages
Overlapping half-years (2016H2, 2017H2, 2018H2, 2019H1, 2019H2, 2020H2, 2021H1) agree within 1-9 names: the department pages list 1-9 people the title-filtered school list lacks (Computer Engineering faculty only on the CE page in 2016-17; Guthaus, Kolaitis; Wiberg, Munday), and the school list has 0-4 the department pages lack (Westphal, Ardestani, Ferguson, Yanik, Chan: ECE/Technology-management titles that mention computer engineering). The school list is therefore a good fill-in, not a replacement; stage 2 must read titles, not slot membership.

## Open half-years (listing_gaps in the charter)
2017H1, 2018H1, 2020H1: no 200 capture of any CS/CE/CSE faculty URL in the half-year. 2023H1: only capture truncated. 2016H1 is covered only by the school-wide list (partial source). Roster years open: 0 (each year has a roster in at least one half).

## Owner questions
1. Computer Engineering 2016-2018 slot: accepted. 2. UC Observatories and QB3 remain as in STAGE-0. 3. The CS/CE merger date (first CSE pages 2018-12) rests on captures only.

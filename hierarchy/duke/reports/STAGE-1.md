# Duke University: stage 1 (sources and captures), 2026-12-10

Task DUKE-S1-1210, branch agent/duke-s1. Gate: `stage-gate duke 0 1` passes; stage 1 reports 0 open roster years.

## Departments and slots
- CS (full): "CS primary faculty", "CS secondary faculty", "CS adjunct and visiting", "CS emeriti".
- ECE (affiliated): "ECE faculty" plus "ECE faculty, page 2..5" (from 2024-08-24).
- STAT (affiliated): "STAT primary faculty".

## URL eras, formats, fixtures (tests/test_duke_listing_formats.py, trimmed real captures, 9 tests)
| dept | era | URL | format |
|---|---|---|---|
| CS | 2016-2019 | cs.duke.edu/people/faculty (PHP table, all categories on one page) | duke_cs_table |
| CS | 2019/20-2023-05 | same URL (Drupal 8 cards) | duke_cs_cards |
| CS | 2023-06- | cs.duke.edu/people/appointed-faculty/{primary,secondary}-faculty, other-faculty/{adjunct-and-visiting-faculty,emeriti} | duke_cs_views |
| ECE | 2016-2024-08 | ece.duke.edu/faculty (Drupal 7 rows, then views with sections) | duke_ece_faculty |
| ECE | 2024-08- | ece.duke.edu/people/ and /people/page/N/ (WordPress, 40 cards, 5 pages, no ?page=N: own slots) | duke_ece_wp_cards |
| STAT | 2016-2017-01 | stat.duke.edu/people/faculty-pages (Drupal 7 table) | duke_stat_table |
| STAT | 2017-2020-08 | stat.duke.edu/people/faculty (Drupal 7 grid) | duke_stat_grid7 |
| STAT | 2020-08- | stat.duke.edu/people/appointed-faculty/primary-faculty (grid; 2023 div.h4 variant) | duke_stat_people |
Slots with several eras use dispatch formats duke_cs_any, duke_ece_any, duke_stat_any. Eras were found with exact-URL CDX and the links in old captures (cs.duke.edu home 2016-2026; stat.duke.edu/people 2017 linked faculty-pages). `[[departments.listing_groups]]`: CS one combined page 2016-2023-05 vs four category pages from 2023-06; ECE one page to 2024-08-23 vs five pages from 2024-08-24.

## Chains
Chain 1: 32808881-32808886. Chain 2 (after ECE WordPress and STAT 2017-2020 formats, replan): 32810560-32810564. `plan_fetch --check`: unplanned slot-halves 0.

## Rows and distinct people per year (4921 rows; CS 196, ECE 330, STAT 116 people overall)
- CS: 2016 64, 2017 62, 2018 67, 2019 75, 2020 106, 2021 81, 2022 86, 2023 133, 2024 100, 2025 104, 2026 99
- ECE: 2016 83, 2017 88, 2018 97, 2019 107, 2020 115, 2021 118, 2022 126, 2023 123, 2024 197, 2025 206, 2026 192
- STAT: 2016 54, 2017 79, 2018 47, 2019 39, 2020 44, 2021 31, 2022 28, 2023 27, 2024 28, 2025 30, 2026 27
Counts include every category the page lists (adjunct, emeriti, research, staff on the ECE WordPress "All Faculty & Staff" list and the 2016-2020 STAT pages); stage 2 filters by title and `division`. ECE 2024+ is higher because the WordPress list includes staff.

## Open half-years (all inside covered years)
- ECE 2018H2, 2020H1: no archived 200 capture; the other half of each year is captured. ECE 2026H2 page 3: not archived (2026H1 has all five pages).
- STAT 2018H2, 2019H1, 2022H2: no capture; the other half of each year is captured.
- CS secondary/adjunct/emeriti before 2023-06: those URLs did not exist; the combined page covers those years.
- The ECE page slots 2-5 show nocapture before 2024-08: they are not slots of those years (group era starts 2024-08-24).
No `listing_gaps` are needed: no department-year is without a roster.

## Notes
- ECE 2025-26 captures first parsed 0: they were real WordPress pages, not challenges.
- Some 2024 captures of the old CS URL show the legacy table layout; parsing is by markup.
- Phone/e-mail never kept. No new reviewed files.

## Owner questions
None.

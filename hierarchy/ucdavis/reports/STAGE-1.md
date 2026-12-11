# UC Davis stage 1 (2026-12-11, task UCDAVIS-S1-1210)

## Departments and slots
- CS (coverage full): slot "CS faculty", two URL eras, both pinned to the dispatch format `ucdavis_cs_any`.
- ECE, Statistics, Mathematics and DataLab are affiliated units: no slots at stage 1.

## URL eras, evidence, formats, fixtures
| era | URL | archived 200 captures | format | fixture |
|---|---|---|---|---|
| 2016-01 to 2020-06 | cs.ucdavis.edu/people/faculty | 51, 20160104..20200306 | `ucdavis_cs_wp_lists` (WordPress h3 sections + li "Name, Ph.D., Title") | tests/test_ucdavis_listing_formats.py (2016-06-02, 2020-03-06 captures) |
| 2020-07 to 2026 | cs.ucdavis.edu/directory | 62, 20200328..20261024 | `ucdavis_cs_sitefarm_cards` (SiteFarm Drupal teasers, one page, group headings h2 to 2025 and h3 in 2026) | 2020-06-07, 2026-04-03 directory captures; /people 2022 and 2025 pagers |
- /people is the same view paged ten per page (9 pages). It has half-year gaps (2020H2, 2021H1, 2023, 2024H1, 2026) and the directory covers everything, so it is not planned.
- /faculty-research (by research area, 2020H2 on) was found as a ladder step-2 source and was not needed.
- The catalog (catalog.ucdavis.edu) was not used: its robots disallows /archive/ and /pdf/ for `*`, and no gap needed it.
- Format notes: lecturers linked to their mail address never keep the mailto; the Staff group is dropped; a group heading is the last title of every row outside "Faculty"; a heading that precedes the cards is bound by `quote_parts` (person excerpt + heading).

## Chain
Jobs 32824498-32824503 (link 1 hit the 59 min limit, link 2 finished the plan; the rest ended in seconds). `plan_fetch.py ucdavis --check`: 0 unplanned slot-halves.

## Rows (listing_rows on the overlay, scratch/onboard44-s1-1210/ucdavis_rows)
2041 rows, 186 distinct people. All 22 half-years 2016H1-2026H2 are `ok`; roster_years_open 0, roster_years_partial 0 (gate 1 JSON below). No listing_gaps are needed.
Distinct people per year (core = Faculty / Department Faculty; External = External Graduate Program Faculty, rank `courtesy`, so stage 2 can leave them out of the core count):
| year | people | core | External Graduate Program Faculty |
|---|---|---|---|
| 2016 | 51 | 34 | 0 |
| 2017 | 58 | 42 | 0 |
| 2018 | 58 | 43 | 0 |
| 2019 | 56 | 41 | 0 |
| 2020 | 121 | 52 | 43 |
| 2021 | 115 | 44 | 47 |
| 2022 | 121 | 41 | 56 |
| 2023 | 128 | 45 | 60 |
| 2024 | 138 | 47 | 64 |
| 2025 | 125 | 47 | 50 |
| 2026 | 127 | 46 | 53 |
The jump in 2020 is the new site, which lists the graduate-group external faculty (43 to 64 people); the WordPress list had none. Rows per half-year by division are in coverage output; 27 External rows carry rank `emeritus` (their own title says so).

## Robots (D-0141)
cs.ucdavis.edu is wayback-only (live probe was a challenge). One archived robots.txt per year 2016-2026 read through the project kit (scratch/onboard44-s1-1210/ucdavis_robots_archived.json): none names ClaudeBot, anthropic-ai, Claude-Web or any project token. 2016-2021 `Disallow: /wp-admin/`; 2022, 2024-2026 Drupal default. The 2023-01-01 copy is `User-agent: * / Disallow: /` (generic, Wayback copies stay allowed; coordinator confirmed no ruling needed).

## Hosts
Live hosts math.ucdavis.edu, datalab.ucdavis.edu, health.ucdavis.edu keep their stage-0 probes (gate 0 passes on the overlay). Nothing was fetched live in stage 1.

## Gates (overlay)
- gate 0: {"stage": 0, "gate": "pass", "open": 0, "hosts": 8}
- gate 1: {"departments": 1, "reviewed_gap_years": 0, "roster_coverage": {"CS": {"partial_or_uncovered": [], "has_roster_source": true}}, "roster_years_open": 0, "roster_years_partial": 0}

## Owner questions
None. Founded years were not touched.

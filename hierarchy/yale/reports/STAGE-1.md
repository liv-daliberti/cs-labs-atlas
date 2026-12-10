# Yale University (yale), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/yale-s1` (not landed). Gate: `atlas stage-gate yale 0 1` **pass** (1 department, 4 reviewed gap years, `roster_years_open` 0). The gate was run with an overlay schools tree (`CS_ATLAS_SCHOOLS_TREE`, `reviewed` linked to this worktree) because `reviewed/` otherwise resolves to the main checkout.

## Departments and slots
- One department, CS (Department of Computer Science, Faculty of Arts and Sciences; its site is part of the School of Engineering and Applied Science since April 2025). EE, SDS, AMTH, FDS and BIDS are `[[affiliated_units]]` and enter at stage 2.
- Slot `CS faculty (cpsc.yale.edu)`: cpsc.yale.edu/people/faculty, 69 exact-URL 200 captures 2016-01-11 to 2025-04-01; format `yale_cpsc_table` (Drupal 7 table, one unpaged page, the A-Z links are a filter). One template for the whole era; fixtures for 2016, 2020, 2024 in tests/test_yale_listing_formats.py cut from real captures (contact lines replaced).
- Slot `CS faculty (engineering.yale.edu)` from 2025-07: the move date is April 2025 (cpsc last 200 capture 2025-04-01, engineering CS faculty first 2025-04-11). The page is built in the browser (a Vue block POSTs `.../computer-science/faculty/load_faculty/4841`), so its archived HTML parses to 0 people (`unusable`, recorded: 2025H2 x2, 2026H2). Format `yale_engineering_cards` reads a RENDERED DOM; fixture from the real rendered capture.
- Wayback holds one capture of the load_faculty feed (2025-04-13, JSON: Primary 36, Secondary 13, Instructional 17, Emeritus 2). It lists the same primary faculty as cpsc 2025-04-01 (differences are name forms only: Dan/Daniel Spielman, Aikaterini/Katerina Sotiraki, Emmanouil/Manolis Zampetakis, Zhitao/Rex Ying; cpsc also lists Alex Lew), so it adds nobody and is not a source.

## Chain and live render
- Capture chain 32812764-32812769 (link 1 did all the work), plus link 32813555 for the engineering slot-halves. `plan_fetch.py yale --check`: 0 unplanned.
- Rendered live roster: `tools/js_render_capture.py` on Slurm job 32813466 (gap 10 s, wait 30 s), one page, robots checked by the tool (engineering robots.txt: only `User-agent: *`, Crawl-delay 10, neither the page nor load_faculty path disallowed). Raw HTTP 200 sha256 0b84fd42..., settled DOM sha256 bc3e2983..., rendered 2026-12-10T12:24:44. Imported through `hierarchy/yale/reviewed/live-listing-sources.json` (complete, expected 76 entries, no pager). No plain GET/POST of the feed was used.

## Rows and people per year (CS; rows | distinct printed names)
2016 41|21, 2017 42|21, 2018 21|21, 2019 25|25, 2020 50|25, 2021 52|27, 2022 59|33, 2023 69|36, 2024 73|37, 2025 37|37, 2026 76|76 (live). 545 rows, 91 distinct names overall.
- Comparability for stage 2: cpsc 2016-2025 lists only the department's own faculty (about 21-37). The 2026 rendered page adds groups: Primary 39, Secondary 18, Instructional 15, Affiliated 2, Emeritus 2; the rows keep the group as `division`. Compare years on Primary faculty only. Short titles ('Professor') drop 'of Computer Science'.

## Open years (`listing_gaps`, no waivers)
- 2018H2 and 2019H1: no 200 capture of the roster between 2018-02-19 and 2019-07-18 (exact-URL CDX incl. letter filter pages and www host; the 2019-04-03 homepage links only /people/faculty).
- 2025H2: archived engineering pages hold no people; the feed was archived once (2025H1).
- 2026H1: only an empty shell archived (2026-07-18 is H2). 2026H2 is covered by the live render.

## Owner questions
1. Rank titles on the 2026 page omit the department ('Professor'); stage 2 should treat Primary Faculty as CS ladder faculty. Recommend yes.
2. `tools/school_hosts.py` records Crawl-delay 2.0 for engineering.yale.edu whose robots.txt says 10 (coordinator logged it). Live requests used at least 10 s.

New reviewed files: hierarchy/yale/reviewed/live-listing-sources.json.

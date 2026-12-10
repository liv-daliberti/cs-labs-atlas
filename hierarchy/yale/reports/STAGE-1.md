# Yale University (yale), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/yale-s1` (not landed). Gate: `atlas stage-gate yale 0 1` **pass** (1 department, 0 reviewed gap years after the 2026-12-10 gap closing, `roster_years_open` 0, `partial_or_uncovered` empty). The gate was run with an overlay schools tree (`CS_ATLAS_SCHOOLS_TREE`, `reviewed` linked to this worktree) because `reviewed/` otherwise resolves to the main checkout.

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

## Open years: none (gap closing 2026-12-10, owner: no accepted gaps)
Branch `agent/yale-s1gap`. Before: 2018H2, 2019H1, 2025H2, 2026H1 open. After: all four covered by the Yale College Programs of Study (YCPS), Computer Science, "Faculty of the Department of Computer Science" by rank. Gate re-run with an overlay schools tree (`reviewed` linked to this worktree): stage 0 pass, stage 1 pass, `listing_gaps` removed.

Source ladder log:
- Step 1 (same page, other copies): cpsc.yale.edu/people/faculty exact-URL CDX (stage 1; letter filter pages, www host) has no 200 capture 2018-02-19 .. 2019-07-18; `cpsc.yale.edu/people/faculty?page=1` and `computerscience.yale.edu/people/faculty` probed 2026-12-10: no 200 capture. Nothing new.
- Step 2: not needed (step 3 closed all four).
- Step 3 (dated official publication): YCPS at `catalog.yale.edu/ycps/subjects-of-instruction/computer-science/` (the current-edition URL; each academic year's edition is printed in the page as "Programs of Study YYYY-YYYY" plus the footer copyright). 81 Wayback 200 captures 2016-01-02 .. 2026-09-17 (every half-year). Slot `CS faculty (YCPS catalog)`, format `yale_ycps_faculty` (fixtures in tests/test_yale_listing_formats.py from the real 2018-06-17 capture and the 2026-2027 page), two eras that only cover the gap half-years:
  - 20180701-20190630: 2018H2 capture 2018-10-06 and 2019H1 capture 2019-03-28, both printed "Programs of Study 2018-2019".
  - 20250701-20260331: 2025H2 capture 2025-08-06 and 2026H1 capture 2026-03-01, both printed "Programs of Study 2025-2026". The era ends 2026-03-31 because the 2026-04-04 capture already prints edition 2026-2027 (editions are published in spring: a 2019-06-05 capture prints 2019-2020 and a 2025-05-26 capture prints 2025-2026). Edition date, not capture date, is the evidence: every used capture was checked for its printed edition.
- Step 4: the only load_faculty feed capture stays 2025-04-13 (exact-URL CDX again). The engineering CS faculty page has 200 captures 2025-04-11 .. 2026-07-18 but all are the empty shell.
- Step 5: not needed.

Completeness against the department pages (names matched after accent and nickname normalisation):
- Edition 2018-2019 lists 44 people: 32 ladder (19 unmarked + 13 marked joint appointments, dagger) + 8 lecturers + 2 emeritus + 2 research (senior lecturer / scientist lines). cpsc 2018H1 lists 20 ladder: 18 of 20 appear in the edition (absent: Drew McDermott, Yang Yang). cpsc 2019H2 lists 24 ladder: the 7 absent from the edition are the 2019-2020 arrivals (Bhattacharjee, Cai, Kim, Soule, Vishnoi, Zhong, Khandelwal), as expected for an edition fixed in spring 2018.
- Edition 2025-2026 lists 59 people: 39 ladder (33 unmarked + 6 joint/secondary) + 16 lecturers + 2 emeritus + 2 research. cpsc 2025H1 lists 37 ladder: 36 of 37 appear (absent: Alex Lew). The live 2026H2 Primary list (39) shares 34 with the edition; the absent five are Feder Cooper, Irie, Immorlica, Lew and one name form of Rex Ying.
- The edition is one list for the academic year, so each pair of half-years has identical rows by construction (2018H2 = 2019H1, 2025H2 = 2026H1); stage 2 should treat them as one observation per academic year. `division` carries 'joint appointment' or 'secondary appointment' for marked people; the catalog also lists lecturers, who are not on the cpsc table.
- Robots (D-0141): catalog.yale.edu live robots.txt (2026-12-10) is `User-agent: *` only; it disallows /archive/, /pdf/, /search/ and others (never read live), names no Claude/anthropic crawler. Charter host `catalog.yale.edu` is `wayback-only`: only Wayback captures of the allowed current-edition URL are used, no live page and none of the /archive/ paths. bulletin.yale.edu (older editions lived there before the move) has `Crawl-delay 10`, no AI group, and no 200 capture of the ycps URL; not used. The Graduate School bulletin (GSAS) was not needed.

## Owner questions
1. Rank titles on the 2026 page omit the department ('Professor'); stage 2 should treat Primary Faculty as CS ladder faculty. Recommend yes.
2. `tools/school_hosts.py` records Crawl-delay 2.0 for engineering.yale.edu whose robots.txt says 10 (coordinator logged it). Live requests used at least 10 s.

Chain ids of the gap closing: 32815739 (did the work), 32816044 and 32816057 (re-plans after the edition check); 32815740-32815743 cancelled unused.

New reviewed files: hierarchy/yale/reviewed/live-listing-sources.json.

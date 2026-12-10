# Huazhong University of Science and Technology (hust): stage 1 sources and captures, 2026-12-10

Gate `stage-gate hust 0 1`: PASS (2 departments, 0 open items, 11 reviewed gap years). Rosters are source observations, not admitted PIs; `roster_years_open` stays listed under the 2026-11-17 correctness gate.

## Departments, slots, formats
- CS (cs.hust.edu.cn): 11 slots in 3 listing groups. `hust_cs_title_table` (2016-2018H1 `teacher/index`, one whole-school table of 198 rows with titles; 2017H2-2021 Webplus directory `szdw/szll.htm` + `szdw/szll/1..8.htm`, reverse-numbered pages), `hust_cs_name_index` (2022H2-2026 `szdw/jsml/axmpyszmlb.htm`, names only).
- CYBER (cse.hust.edu.cn): 7 slots in 2 groups. `hust_cse_team_list` (`szdw/js.htm`, `fjs.htm`, `js1.htm`, 2019-2023H1), `hust_cse_dept_ranks` (2023H2-: `wlkjaqx`, `xxaqx`, `mmkxyjsx`, `jcxkpt`).
- Fixtures: `tests/test_hust_listing_formats.py` (cut from real captures; contact cells scrubbed). Affiliated units (SSE, EIC, AIA) get no slots (stage 2).
- Chain: 32809843-32809848 (links 1-4 hit the 59-minute limit and resumed; link 5 `unplanned slot-halves: 0`).

## Rows and people
rows 4,178; distinct people per year (rows): CS 2016 201 (399), 2017 207 (409), 2018 208 (833), 2019 176 (626), 2020 140 (160), 2021 51 (71), 2022 145 (146), 2023 143 (143), 2024 146 (291), 2025 151 (301), 2026 160 (315). CYBER 2023 90 (170), 2024 90 (180), 2025 28 (56), 2026 65 (78).

## Paged Webplus check (page's own 共N条 count vs parsed)
2019H1/H2 union 176 = 共176条 (9 pages); 2018H2 union 168 = 共168条 (2018H1 captures differ in time: 166 vs 168/174); 2020H1 union 140 = 共140条 (7 pages); 2021H1 51 of 131 and 2021H2 20 of 132 are partial (pages not archived). Page size varies by year (20 or 39 rows), so the page count K changes; files 1-8 cover up to nine pages. `is_paged` does not recognise this pager (see shared-tool note).

## Open years (listing_gaps, not waived)
CS 2020 (counts match; group reports a 9-page-era slot missing) and 2021 (partial; no szll capture after 2021-12-05, so 2022H1 has none). CYBER 2016-2018 (nothing archived before 2019-10-08; the school's own introduction says it was founded in 2016), 2019-2020 (captures hold an empty script-filled list), 2021-2022 (no capture), 2025-2026 (partial department pages).

## Titles after 2022H2
CS 教师名录 prints names only. A titled source was probed once: the by-rank pages `jsfc_js.jsp` (wbtreeid 1553, 教授/研究员, 60 names) is archived 2024H2-2026, but `jsfc_fjs.jsp` (1554) and `jsfc_js1.jsp` (1555) have no archived 200 capture, and the live pages return an empty list. No complete titled roster; the names-only era stays. No JS render was run.

## Owner questions
1. CS 2022H2-2026 names-only roster (no ranks): keep as is (recommended, Fudan precedent); ranks would come from stage-2 profile or DBLP evidence.
2. CYBER 2016-2018: leave open (recommended); founding year 2016 comes from the school's own live introduction, no archived roster exists.

## Shared-tool note
`listing_formats.is_paged` / `page_links` ignore the Webplus pager `共N条 1/K` with reverse-numbered `dir/K-1.htm ... dir/1.htm` pages; suggested fix: treat it like the `p_pages` case. Worked around here with one slot per page file.

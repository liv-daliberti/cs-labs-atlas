# Arizona State University: stage 1 (sources and captures), 2026-12-10

Task ASU-S1-1210, branch agent/asu-s1. Gate: `bin/atlas stage-gate asu 0 1` PASS (run from the worktree with a `CS_ATLAS_SCHOOLS_TREE` overlay, see below).

## Departments and slots
- SCAI, School of Computing and Augmented Intelligence (full; formerly CIDSE, the Fulton Schools' computing school). The charter's "renamed 2022" is about a year late: scai.engineering.asu.edu is archived from 2021-08, cidse.engineering.asu.edu to 2021-08.
- ECEE, School of Electrical, Computer and Energy Engineering (affiliated, slots only).
- Not slots: AME, SMSN (stage 2); SCAI "Academic professionals" (staff-type titles, 1 entry in 2022).

| Slot | Eras (URL, captures) | Format |
|---|---|---|
| SCAI faculty | cidse /facultyandresearch/directory/faculty/ 2016-2018; cidse /faculty/ 2019-08 to 2021-06; scai /faculty/ 2021-09 to 2024-03; faculty.engineering.asu.edu/directory/scai/rank 2025- (script shell) | asu_scai_any |
| SCAI lecturers and research faculty | cidse .../directory/lecturers-and-research-faculty/ 2016-2018 | asu_scai_any |
| SCAI instructional faculty | cidse /faculty/instructional-faculty/ 2019-11 to 2021-06; scai /instructional-faculty/ 2021-10 to 2023-12 | asu_scai_any |
| SCAI research faculty | cidse /research-faculty/ 2019-06 to 2021-06; scai /research-faculty/ 2021-10 to 2024-04 (2-4 entries per page: below the 5-entry usability floor, so unusable; the pages are real) | asu_scai_any |
| SCAI emeritus | cidse .../directory/emeritus/ 2016-2018; cidse /emeritus/ 2020-2021 (1 entry: unusable); scai /faculty/emeritus/ 2021-10 to 2023-12 | asu_scai_any |
| ECEE directory | ecee /directory/ 2016-2017 (Divi portfolio); /directory-page/ 2019-08 to 2023-02 (every group); /directory/ 2023-2024 (every group); rank page 2024-08- (script shell) | asu_scai_any |
| both | live: search.asu.edu web-directory API, rank_group=1 (Faculty), 2026-12-10 | asu_webdir_api |

Era evidence: homepage links of the 2016 (cidse, ecee), 2018 (ecee), 2020 (cidse faculty menu) and 2025 (scai) captures; each URL then checked by exact CDX. `listing_groups` (every faculty category per era): 2016-2019-08 {faculty, lecturers and research, emeritus}; 2019-08 to 2021-09 {faculty, instructional}; 2021-09 to 2024-06 {faculty, instructional, emeritus}. Research faculty is left out of the groups because its pages are below the usability floor.

## Formats and fixtures (tests/test_asu_listing_formats.py, 10 tests)
asu_cidse_portfolio (86-94 faculty per page; titles from the page's own filter-header labels, the emeriti page's own "Emeritus" heading), asu_scai_divi_posts (72-75 per faculty page, 64 in 2024; ECEE directory-page 163, 2023 directory 146), asu_ecee_portfolio (91, staff dropped), asu_webdir_shell (0 people by design), asu_scai_any (dispatch), asu_webdir_api (live JSON: 123 SCAI, 94 ECEE). None of the pages is paged. Shared code touched: `listings/scripts/json_people.py` gained one branch (`asu_webdir_blocks`) so the JSON gets a quote text.

## Chain and rows
Chain 32810806-32810811 (links 1-4 timed out at 59 min and resumed; link 5 finished, 0 unplanned slot-halves). Rows 3,934 (53 archived captures + 217 live rows).

| Dept | Year: rows / distinct names |
|---|---|
| SCAI | 2016 288/128, 2017 284/124, 2018 149/128, 2019 113/108, 2020 97/97, 2021 242/130, 2022 192/122, 2023 235/123, 2024 64/64, 2026 123/123 |
| ECEE | 2016 186/98, 2017 193/97, 2019 167/167, 2020 326/176, 2021 324/174, 2022 293/161, 2023 287/145, 2024 277/138, 2026 94/94 |

2019-2020 SCAI counts are lower: no archived lecturer/research/emeritus pages exist for those years.

## Live supplement (JS-built roster)
The 2024-08 to 2026 rank pages fill their list in the browser. A Slurm render (job 32813368, `js_render_capture.py`, robots allowed, 3 s gap, TMPDIR in scratch) showed the widget's own call: `search.asu.edu/api/v1/webdir-profiles/faculty-staff/filtered?...rank_group=N`. The tab-and-pager DOM is partial after one render, so the same JSON call was saved with `school_web.live` (robots of search.asu.edu: only `User-agent: *`, no /api rule, no group naming our crawler; 2 s delay) and entered through `hierarchy/asu/reviewed/live-listing-sources.json` (`tools/live_listing_manifest.py`). rank_group 1 = Faculty (SCAI dept ids 1661,393876; ECEE 1663); groups 2 and 3 (academic professionals, staff) are not used. Six emeriti/research people have no `primary_title` and use `home_rank_description`. It covers 2026H2 only. The render itself is stored in `js_render` but not used (the raw fetch was a 301 to the slash-less URL).

## Open years (listing_gaps recorded in the charter)
SCAI 2019 (no H1 pages), 2024 (nothing archived after 2024-04; rank page script-only), 2025, 2026H1; ECEE 2018 and 2019H1, 2025, 2026H1. Gate prints roster_years_open 4: SCAI 2024, 2025; ECEE 2018, 2025.

## New reviewed file and overlay
`hierarchy/asu/reviewed/live-listing-sources.json` exists only on this branch. `listing_rows` and the gate were run with `CS_ATLAS_SCHOOLS_TREE=scratch/onboard44-s1-1210/asu-schools-tree` (a tree whose `asu/reviewed` points at this worktree, the other directories at the main schools tree). After landing, re-run the gate on main.

## Owner questions
1. Using the search.asu.edu JSON (the directory's own API) for the live roster: recommend accept (robots allow it; it is the exact call the page makes).
2. Research-faculty and 1-person emeriti pages (2-4 entries) fall below the 5-entry floor; recommend leaving them out of the groups (as done) and adding the people at stage 2 if a candidate review needs them.

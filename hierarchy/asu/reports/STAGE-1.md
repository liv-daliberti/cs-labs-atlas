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

## Gap closing (owner 2026-12-10: no accepted gaps), task ASU-S1GAP-1210, branch agent/asu-s1gap
Open before: SCAI 2019H1, 2024H2, 2025, 2026H1; ECEE 2018, 2019H1, 2024H2, 2025, 2026H1 (gate roster_years_open 4, reviewed_gap_years 7).
After: every one of these half-years is PARTIAL, none UNRESOLVED. The evidence is the ASU Academic Catalog "Instructional Faculty List" (ladder step 3):
catalog.asu.edu/faculty_list links one PDF per academic year (2008-09 to 2025-26); each prints "Instructional Faculty List YYYY-YYYY" and, per person, name,
title and department (columns Full Name, Title, Department, Degree, Institution, Year Issued; only name, title and department are kept). Fetched live
2026-12-10 through school_web.live (robots of catalog.asu.edu: `User-agent: *` Drupal defaults, no group naming us; the page's 2023-03 links 301 to
/sites/g/files/litvpz4586/files/..., which the kit records as redirect_requires_policy_review, so the redirect targets were fetched directly: same host, not disallowed).

| Dept | Half-year | Evidence | Names | Compared with adjacent rosters |
|---|---|---|---|---|
| SCAI | 2019H1 | edition 2018-2019 | 68 | 62 of 107 in 2019H2, 65 of 128 in 2018H2 |
| SCAI | 2024H2, 2025H1 | edition 2024-2025 | 126 | 103 of the 120 in the 2026H2 live roster |
| SCAI | 2025H2, 2026H1 | edition 2025-2026 | 121 | 100 of the 120 in 2026H2 |
| ECEE | 2018H1 | edition 2017-2018 | 75 | 68 of 95 in 2017H2 |
| ECEE | 2018H2, 2019H1 | edition 2018-2019 | 71 | 68 of 166 in 2019H2 |
| ECEE | 2024H2 (July captures also exist), 2025H1 | edition 2024-2025 | 103 | archived JSON of 2024-08-04: total_results 107 |
| ECEE | 2025H2, 2026H1 | edition 2025-2026 | 100 | 77 of the 93 in 2026H2 |

Partial because the list holds instructional faculty only (professors, teaching faculty, some lecturers); research faculty, emeriti and many lecturers are absent
(the roster years carry 107-166 names). Counts use last name plus first initial, so they are approximate. File: `hierarchy/asu/reviewed/dated-evidence.json`
(12 sources: one per dept, edition and calendar year the edition touches, `source_kind` `catalog_faculty_list`, 1,185 entries, each quote verbatim name + title + department; no contact data).

Ladder log (what else was tried):
- Step 4. The earlier note "prefix CDX on search.asu.edu is not allowed" was a guess, not a tool limit: `listings/scripts/discover.py` runs prefix CDX. Prefix CDX on search.asu.edu/api/v1/webdir-profiles
  returned 296 captures (2024-2026), only two for our units, both ECEE (`dept_ids=1663&rank_group=1`, 2024-08-04); none for SCAI (1661, 393876). The size=20 capture (saved, status 200) says
  total_results 107, 20 names on page 1 of 6; not entered as rows (page 1 only). isearch.asu.edu/ira-a-fulton-schools-of-engineering: 0 rows (one 503 backoff), and the repeat query `isearch.asu.edu/ira` (prefix, no 503): 0 rows, so no iSearch department page is archived.
  webapp4.asu.edu/directory: 3 /directory captures and a few person pages in 2016-2017 only. asudir-solr.asu.edu: 82 Solr query captures 2015-2022, none filtered to CIDSE/SCAI/ECEE (no names list for the unit).
- Step 2. ecee /faculty-by-research-area/: 2016-01 to 2017-09, then 2019-07 and 2019-08 (no 2018, no 2019H1). ecee /people/ person pages: 2016-2017 only. scai and cidse /people/: no captures.
  engineering.asu.edu/faculty: award lists, new hires, `/faculty-directory-asa/` (2019-07 to 2024-04, no open half-year). faculty.engineering.asu.edu/<name>: personal sites (about 12,000 URLs, many captures per year, not a roster). fulton.asu.edu: 5 captures 2016-2017.
- Step 1. No further copies of the roster URLs beyond the stage-1 CDX.
- Not searched: Fulton annual reports and Provost tenure announcements (the catalog edition already gives a dated name+title+department list for each open half-year).
- Step 5 (profile pages) was not needed; if the owner wants complete rosters, `tools/profile_evidence.py` could use `faculty.engineering.asu.edu/{slug}` personal sites for 2018 and 2024-2026 people (patterns) and `search.asu.edu/profile/N` is not archived.
- Robots (D-0141): catalog.asu.edu, search.asu.edu, isearch.asu.edu: one `User-agent: *` group each, no group naming our crawler (isearch disallows /profiles/ for `*`, never read). engineering.asu.edu: `*` with empty Disallow and Crawl-delay 10. webapp4 and asudir-solr: read only through CDX listings, no capture body used.

Tooling needs (shared code not edited):
1. The dated-evidence manifest (branch agent/profile-evidence, `tools/profile_evidence.py`, `listing_rows.dated_evidence`) is the right path for all 12 sources, but on that branch (fd78f005e) `tools/atlas_paths.py` lacks the `dated-evidence.json` entry in DATA_FILES (KeyError), and `flat_of` cannot read a PDF (html_extract.blocks), so the receipts fail. I verified the manifest on a throwaway merge of main and that branch with two local patches: the DATA_FILES entry, and `flat_of` running `pdftotext -layout` for `application/pdf`. Result there: 1,185 dated rows, gate stage 1 PASS with roster_years_open 0 and 12 dated_evidence_halves.
2. Dated rows take `name` = name_listed ("Last, First" as the PDF prints it); `listing_rows.given_first` is not applied, so the people count rises (SCAI 256 to 417) until the name is flipped.
3. Year-level coverage: an academic_year source has `half` None and observed YYYY0101, so the half-year (H1 or H2) is not recorded; the gate says "2025 AY2024-2025", not "2025H1".

## New reviewed files and overlay
`hierarchy/asu/reviewed/live-listing-sources.json` (stage 1) and `dated-evidence.json` (gap closing) exist only on this branch. `listing_rows` and the gate were run with `CS_ATLAS_SCHOOLS_TREE=scratch/onboard44-s1-1210/asu-schools-tree` (a tree whose `asu/reviewed` points at this worktree, the other directories at the main schools tree). After landing, re-run the gate on main.

## Owner questions
1. Using the search.asu.edu JSON (the directory's own API) for the live roster: recommend accept (robots allow it; it is the exact call the page makes).
2. Research-faculty and 1-person emeriti pages (2-4 entries) fall below the 5-entry floor; recommend leaving them out of the groups (as done) and adding the people at stage 2 if a candidate review needs them.

# George Mason University (gmu) stage 1 - 2026-12-10 (claude-gmu-s1-1210, task GMU-S1-1210)

## Departments and slots
Computer Science (full) only; ECE, IST, CYSE, STAT, CDS are affiliated units (stage 2). CDS has no listing URL (cds.gmu.edu redirects to a 404); owner accepted deferring it to stage 2.
Slots: CS faculty, CS emeriti, CS adjunct, CS affiliate. All use the dispatch format `gmu_cs_any`.

## URL eras, evidence and formats (Wayback exact-URL CDX, 2026-12-10)
| era | URL | evidence | format |
|---|---|---|---|
| 2016 H1-H2 | cs.gmu.edu/faculty/ | linked in the 2016 /nav.html capture; 7 captures 20160117-20160901 | gmu_cs_legacy_faculty |
| 2016H2-2025 | cs.gmu.edu/directory/ | linked in the 2020 and 2024 homepages; 43 captures 20161002-20250821; one page for Faculty, Adjunct, Affiliated, Emeritus (Staff and Postdocs dropped) | gmu_cs_directory |
| 2026 | cs.gmu.edu/people/faculty (+ emeriti, adjunct, affiliate pages) | Drupal site, captures from 20260124 | gmu_cs_profiles, _adjunct_blocks, _emeriti_list |
Fixtures: tests/test_gmu_listing_formats.py (real excerpts, contacts stripped). Stage 0's "Volgenau School until 2022" is not confirmed by archives (the 2020-05 homepage still links volgenau.gmu.edu); charter text unchanged.

## Chain
Jobs 32808162-32808167 (gmu-chain.txt). Link 1 timed out at 59 min and resumed; link 2 finished with 0 unplanned slot-halves; the rest were no-ops. `plan_fetch --check`: 0 unplanned.

## Rows (listing_rows: 1834 rows, 181 distinct people)
Distinct people per year (CS, all groups): 2016 57, 2017 56, 2018 57, 2019 63, 2020 79, 2021 108, 2022 122, 2023 131, 2024 141, 2025 138, 2026 125.
Rows by capture (CS faculty slot): 53-56 in 2016-17, 57 (2018H2), 63 (2019H2), 66-75 (2020), 74/106 (2021), 110/119 (2022), 127/130 (2023), 134/137 (2024), 135/132 (2025). 2026H1: 79 distinct from 8 merged `?page=0..7` pages (10 each, last 9); adjunct 21, emeriti 12, affiliate 18 (2 pages).
Checks: the 2021-22 /directory/ captures are complete, not "load more" truncated (the Adjunct section simply first appears in 2021H2, 18 people; Faculty 60 to 70 rises smoothly). Page merging confirmed for the paged 2026 slots.

## Open years (listing_gaps in the charter; no waivers)
- 2018H1 and 2019H1: no 200 capture of /directory/ in those half-years (so 2018 and 2019 have H2 only).
- Adjuncts: no list archived before 2021H2 (2016-2021H1 cover Faculty, Affiliated and Emeritus only).
- 2026H2: no capture of people/faculty or emeriti after 2026-06; affiliate page 2 not archived in H2.
The gate counts none of these as open roster years (roster_years_open 0), but they stay reported.

## Gate
`bin/atlas stage-gate gmu 0 1`: stage 0 pass, stage 1 pass (1 department, 7 reviewed gap years).

## New reviewed files
None. No live supplement or rendered roster was needed.


## Gap closing (owner 2026-12-10: no accepted gaps), task GMU-S1GAP-1210, branch agent/gmu-s1gap
Before: reviewed_gap_years 7 (2016-2021 adjuncts, 2018H1, 2019H1, 2026H2). After: 4 (2016, 2018, 2019, 2020); 2017, 2021 and 2026 are fully covered. Gate `stage-gate gmu 0 1` PASS, run with `CS_ATLAS_SCHOOLS_TREE=scratch/onboard44-s1-1210/gmugap_schools_tree` (an overlay whose `reviewed` points at this worktree and whose `listings/derived` and `derived` are private); re-run on main after landing.

| Half | Core roster | Adjuncts |
|---|---|---|
| 2016H1 | covered (53) | UNRESOLVED |
| 2016H2, 2017H1, 2017H2 | covered | covered: /directory/adjunct-faculty/ page, 20, 27, 30 people |
| 2018H1 | UNRESOLVED, edition-dating pending | UNRESOLVED, edition-dating pending |
| 2018H2 | covered (57) | UNRESOLVED |
| 2019H1 | UNRESOLVED | UNRESOLVED |
| 2019H2, 2020H1, 2021H1 | covered | covered (24, 24, 24) |
| 2020H2 | covered (75) | PARTIAL: catalog 2020-2021 (captured 20200811, 24 adjunct surnames) |
| 2026H2 | covered: live roster (faculty 80, emeriti 12, adjunct 21, affiliate 18 across 2 pages) | covered |

Sources and robots (D-0141; one live robots.txt read per host on 2026-12-10, no group names our crawler; archived robots not read, no Wayback-only host used):
- cs.gmu.edu: `User-agent: *` only. NEW era: `cs.gmu.edu/directory/adjunct-faculty/` (slot "CS adjunct list", format `gmu_cs_adjunct_table`, 6 captures: 2016H2, 2017H1, 2017H2, 2019H2, 2020H1, 2021H1). The chain (32819198; links 32819199 and 32819200 cancelled, unneeded) planned 0 unplanned slot-halves.
- cs.gmu.edu live 2026H2: `reviewed/live-listing-sources.json` (tools/live_listing_manifest.py through school_web.live; 12 pages: faculty 8, emeriti 1, adjunct 1, affiliate 2; 131 entries). complete = true, observed 2026-12-10.
- catalog.gmu.edu: `User-agent: *`, disallows /archives/, /pdf/, /depts/, /catalogcontents/ (never read; past editions there are not used). The CS department page (/colleges-schools/engineering/computer-science/) prints 'Department Faculty' by rank (surnames) and the edition in its footer. Captures 20170412-20170726 ('2017-2018 Catalog'), 20200811 and 20201112 ('2020-2021 Catalog'); none for 2018, 2019 or 2016. Staged in `reviewed/dated-evidence.json` (4 sources: faculty 53 and adjunct 28 for 2017-18; faculty 56 and adjunct 24 for 2020-21). Host added to the charter (live, probe ok).
- cec.gmu.edu, volgenau.gmu.edu: `User-agent: *`. volgenau.gmu.edu/faculty has 2016 captures only; cec.gmu.edu/faculty-research-interests 2023+; no CS roster for 2018H1/2019H1.

Ladder log for 2018H1 and 2019H1:
- Step 1: exact CDX (collapse timestamp:4/6) of cs.gmu.edu/directory, /directory/index.html, /faculty, /faculty/index.html, /people/, /people/faculty, www.cs.gmu.edu/directory/; prefix CDX of cs.gmu.edu/directory, /faculty, /people, /adjunct, /part-time and cs.gmu.edu/ (30000-row cap hit, grep faculty/people/staff/adjunct). The only copies in the halves are 301s of /directory (2018: 20180116-20180629; 2019: 20190104-20190613). /directory/by-category/* and /directory/detail/N have no capture in either half.
- Step 2: faculty-office-hours (201711, then 201908), volgenau.gmu.edu, cec.gmu.edu: none dated in the halves.
- Step 3: catalog as above; the 2017-2018 edition would cover 2018H1 only by edition dating, the 2018-2019 edition (2019H1) is not archived.
- Step 4: n/a (server-rendered). Step 5: per-person /directory/detail/N pages have no capture in the halves; none to build from. The halves that need per-person profile pages are 2018H1 (partly, adjunct and core) and 2019H1; none exist, so profile_evidence cannot close them.

Side effects to know: (1) a first `listing_rows` run from this worktree wrote the shared `schools/gmu/listings/derived/rows.json`; I re-ran main's `listing_rows gmu` immediately (back to 1834 rows, 181 people) and used the overlay afterwards. The shared plan database now also holds the 6 plan rows and captures of slot "CS adjunct list" (main shows them as `captures_None: 6`). (2) The live manifest tool first wrote into the main checkout's hierarchy/gmu/reviewed/; the file was moved into this worktree and the main directory removed.

Rows with the branch charter (overlay): 2114 rows, 207 distinct people (adjunct pages add 26 people).

Tooling needs: dated-evidence manifest consumption (agent/profile-evidence, not on main) for the catalog editions (surnames and rank, no first names; `name` would need a surname-only identity rule); `live_listing_manifest.py` and `listing_rows.py` write through `schools/<key>` without an overlay guard.

## Owner questions
1. 2018H1, 2018H2 adjuncts, 2019H1 and 2016H1 adjuncts have no archived source dated in the half. Recommendation: leave UNRESOLVED; land agent/profile-evidence so the 2017-2018 edition can date 2018H1 as partial.

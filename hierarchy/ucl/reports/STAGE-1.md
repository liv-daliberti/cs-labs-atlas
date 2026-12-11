# University College London (ucl), stage 1: sources and captures

Date: 2026-12-11. Branch `agent/ucl-s1` (not landed). Gate: `atlas stage-gate ucl 0 1` pass (1 department, 0 reviewed gap years, roster_years_open 0, roster_years_partial 0).

## Departments and slots
- One department slot: CS (Department of Computer Science, Faculty of Engineering Sciences), slot `main`, format `ucl_cs_any` (dispatch over `ucl_cs_legacy_staff` and `ucl_cs_drupal_tables`). Gatsby, AI Centre, EEE, Statistical Science and Information Studies are `[[affiliated_units]]`: no slots at stage 1.

## URL eras (evidence: exact-URL CDX plus sampled captures; all unpaged, `is_paged` false)
| Era | URL | Captures | Format / fixture |
| --- | --- | --- | --- |
| 2016-2019 | www.cs.ucl.ac.uk/people/ (TYPO3 tabs; www0 host from 2018-11) | 2016H1-2019H2 | legacy list after `<a name="academicstaff">`; 20170620 |
| 2020-2025H1 | www.ucl.ac.uk/computer-science/people/computer-science-academic-staff (Drupal, Name/Role/Email tables) | 2020H1-2025H1 (19) | Role tables; 20200619, 20220706, 20240525 |
| 2023H2 | www.cs.ucl.ac.uk/people/ (same legacy list, static page) | 20230831 | legacy; fixtures 20200919, 20240508 |
| 2025H2-2026 | www.cs.ucl.ac.uk/people/ | 20251003, 20260220, 20261016 | legacy |
- Not rosters: www.cs.ucl.ac.uk/people.html (landing, identical 15,569 bytes in 2016/2018/2023); www.ucl.ac.uk/engineering/computer-science/people (card landing from 2025-06, links to the pages below); `.../computer-science-academic-staff` under /engineering/ and `.../cs-people/...`, `.../people-6/...`, `.../people/academic-staff` have no 200 capture; the live `/engineering/computer-science-academic-staff` (target of the people-6 redirect) answers 403 (not overridden); `.../people/academic-staff-ucl-profiles` has two 2026H1 captures (a UCL Profiles pointer, JS search, not parsed).
- Tests: tests/test_ucl_listing_formats.py (6 real capture fixtures, contact cells removed). Titles: legacy list has none, so the list's own heading 'Academic Staff' is the title; central site uses the printed Role.

## Chain
Capture chain 32831991..32831996 (finished 2026-12-11 16:47 UTC); one replan of `main` plus plan_fetch added 2023H2 (era added in Phase B).

## Rows and distinct people per half-year (CS)
2016 103/105, 2017 110/113, 2018 111/117, 2019 120/125, 2020 100/114, 2021 116/118, 2022 122/124, 2023 134/170, 2024 138/141, 2025 142/202, 2026 216/215. Total 2,956 rows; 269 distinct printed names.

## Era 3 review (Phase B note 1)
The legacy page is NOT stale: its 2025-2026 captures add people hired after 2022 (e.g. Abramsky, Aksit) and lack departed ones. It is wider than the central list (2024: 183 legacy names in the 20240508 capture vs 141 central; 2025H1 142 central vs 202 on 20251003). Most 'only in one list' names are the same person under different forms (Geoff/Geoffrey Parker, Danail/Dan Stoyanov, Brooks Paige/Timothy Paige), but the legacy list also carries staff the central page does not (no title column, so rank cannot be filtered). Kept as the only archived roster for 2023H2 and 2025H2-2026; the jump 142 -> 202 at 2025H2 is a source change, not growth. Open for the census: filter by rank/profile evidence.

## Open years
None (every half-year 2016H1-2026H2 has a roster). 2023H2 was nocapture on the central URL; closed by ladder step 1 (same department's legacy page, 20230831). 2025H2-2026: engineering-site rosters have no archived copy and the live one answers 403; ladder step 1 (legacy page) used.

## Robots (D-0141), www.cs.ucl.ac.uk (wayback-only) and www0
Archived robots.txt per year (CDX, exact URL): 2016, 2017, 2021, 2024, 2025 are 200 with the empty-file digest (0 bytes: no rules); 2018, 2022, 2023 revisits of the same digest; the www0 copies of 2019, 2020 and 2026 (one digest, VAU5I6R..., read from 20190101) are `User-agent: *` Disallow lists (/cgi-bin/, /admin/, /news/, /staff-old/ and others, not /people/) and name no crawler. Read: 20160102 (empty), 20190101 www0 (generic `*` only). The 2026-02-07 capture carries the same digest as the one read. None names ClaudeBot, anthropic-ai, Claude-Web, Claude-User, Claude-SearchBot or the project tokens. www.ucl.ac.uk and profiles.ucl.ac.uk robots are stage-0 verified.

## New reviewed files
None.

## Owner questions
1. Legacy list is broader than the central list (no ranks). Recommend keeping it for 2023H2 and 2025H2 on and letting the stage-2 census apply rank evidence (UCL Profiles) before counting PIs.

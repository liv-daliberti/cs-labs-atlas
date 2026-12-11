# University of Minnesota Twin Cities (umn), stage 1: sources and captures

Date: 2026-12-11. Branch `agent/umn-s1` (not landed). Gate 0 and 1: PASS (2 departments; `roster_years_open` 0, `roster_years_partial` 0; two reviewed gap years; dated-evidence halves CSD 2017 H2 and 2018 H1).

## Departments and slots
- CSE (Department of Computer Science and Engineering, Twin Cities) and CSD (Department of Computer Science, Duluth campus; same legal university, owner scope D-0135). ECE, ISyE and Statistics are affiliated units and enter at stage 2.
- CSE slots: `CS&E faculty (legacy host)` www.cs.umn.edu/people/faculty (2016-2020-10, Drupal 7, `umn_cs_d7_faculty`); `CS&E faculty (college site)` cse.umn.edu/cs/faculty-directory (2020-11 to 2021-10), /cs/faculty (2021-10 to 2023), /cs/faculty-instructor-directory (2024-), all `umn_cse_any` (Drupal 7/10 dispatch).
- CSD slots: `Duluth CS faculty (legacy host)` www.d.umn.edu/cs/faculty.html (2016), .../faculty/index.html (2017), `umn_duluth_cs_legacy`; `Duluth CS faculty (SCSE site)` scse.d.umn.edu/.../computer-science-department/faculty-staff (2017-2022) and /faculty (2023-), `umn_scse_any`. Duluth cards without a printed title are kept names-only.
- Fixtures: tests/test_umn_listing_formats.py, cut from real stored captures (20160309, 20200509, 20160608, 20170318, 20170713, 20200616, 20210510, 20211016, 20240613, 20240602). No paged slots.

## Captures and rows
- Chain 32824855-32824860 (finished 2026-12-11 08:50 UTC); `plan_fetch umn --check`: 0 unplanned slot-halves.
- `listing_rows`: 1,876 rows (1,862 listing + 14 dated-evidence), 122 people in CSE, 30 in CSD.
- Distinct people per year, CSE: 2016 56, 2017 55, 2018 61, 2019 65, 2020 63, 2021 84, 2022 83, 2023 84, 2024 77, 2025 73, 2026 78. CSD: 2016 15, 2017 21, 2018 21, 2019 21, 2020 21, 2021 23, 2022 19, 2023 21, 2024 23, 2025 22, 2026 23.
- The CSE college-site slot for 2020 H2 parses 0 entries (unusable), but the legacy host covers that half.

## Open half-years (owner rule 2026-12-10: no accepted gaps)
- CSD 2018 H1: PARTIAL, ladder step 3. Dated source: department newsletter Bulldog Bytes 2017-2018 (live PDF, receipted in reviewed/dated-evidence.json), names 7 faculty. Steps 1-2: scse captures are 2017-07 then 2018-08; www.d.umn.edu/cs/faculty* redirect to scse from 2017-06.
- CSE 2018 H2: UNRESOLVED. Step 1: www.cs.umn.edu/people/faculty captures end 2018-06-08, resume 2019-02-26. Step 2: no 200 sibling pages in the half. Step 3: graduate catalog PDFs print no faculty names; cse.umn.edu news captures stop 2018-08-13 and name no roster; the college Honors and Awards 2018 page names no CS&E faculty July-December. Step 5: the roster's homepage links are www-users.cs.umn.edu, whose robots.txt names ClaudeBot/anthropic-ai (host `none`); experts.umn.edu answers 403. Full log in the charter's listing_gaps.

## Hosts and robots
www-users.cs.umn.edu: none (ClaudeBot and anthropic-ai Disallow: /). msi.umn.edu: none (as stage 0). catalogs.umn.edu: Wayback-only, archived robots 2016-2018 name no crawler of ours (D-0141). www.cs.umn.edu, www.d.umn.edu, www.ece.umn.edu, conservancy.umn.edu: Wayback-only.

## New reviewed files
hierarchy/umn/reviewed/dated-evidence.json (CSD newsletter, 7 names). New profile format `umn_personal_profile` (tools/profile_formats.py) is registered and tested but unused, since its only host is barred.

## Owner questions
1. CSE 2018 H2 has no obtainable source (all routes barred or empty). Recommend: owner decides whether to accept a founded/continuity treatment, or provide a dated CS&E source (for example a 2018-19 CS&E annual report held locally).
2. Was Duluth/Rochester IN scope as decided at stage 0 (D-0135)? Unchanged; no new question.

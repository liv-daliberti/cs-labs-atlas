# Texas A&M University (tamu): stage 1 report, 2026-12-10 (task TAMU-S1-1210)

Gate: `stage-gate tamu 0 1` passes. Roster years open: 0 (gap pass 2026-12-10, branch `agent/tamu-s1gap`, below).

## Departments and slots
One department slot, `CSE faculty` (Department of Computer Science and Engineering). ECE, ISEN and Statistics are `[[affiliated_units]]` and get no stage-1 slots (stage 2).

## URL eras, formats, fixtures
| era | URL | evidence | format | entries in sample captures |
|---|---|---|---|---|
| 2016-2018 | engineering.tamu.edu/cse/people/faculty | the old CSE homepage (engineering.tamu.edu/cse/, 2016/2017 captures) links only `/cse/people`; that answers 302 in the 2017 and 2018 captures, and the Location read from those stored 302s is `/cse/people/faculty`; one exact CDX query: 23 monthly 200 captures 20160129..20180113 | `tamu_cse_people_records` (one `div.record` per person) | 49 (2016-06), 51 (2017-06), 55 (2018-01); no pager |
| 2019-2026 | engineering.tamu.edu/profile-data.json | `/cse/profiles/index.html` is an empty shell in every capture; `cfprofiles.js` (read live, robots 404 = no rules) loads `/profile-data.json`; 22 Wayback captures 2019-03..2026-11 | `tamu_cse_profile_feed` (tag `cse`, or `csce` in a tag set) | 60 / 71 / 94 Faculty (2019-03, 2022-04, 2025-06) |

The slot uses the dispatch format `tamu_cse_any`. Fixtures: `tests/test_tamu_listing_formats.py` (9 tests with the imports/path tests), cut from stored captures with contact and image fields removed. Divisions kept: Faculty, Emeritus Faculty, Affiliated Faculty (owner-accepted); Staff and `_archive` dropped.

## Chain
Links 32809201-32809206, then (after the 2016-2018 era was found and the plan forgotten with `replan.py tamu CSE`) 32809485, 32809486. All COMPLETED. `plan_fetch --check`: 0 unplanned.

## Rows (distinct people per half-year, Faculty / Emeritus / Affiliated)
2016H1 49, 2016H2 50, 2017H1 55, 2017H2 54, 2018H1 55 (Faculty only; the old page has no other groups).
2019H1 58/12/21, 2019H2 60/13/20, 2020H1 59/14/11, 2020H2 64/14/11, 2022H1 69/15/8, 2022H2 78/16/7, 2023H1 78/17/7, 2024H1 79/17/9, 2024H2 79/17/9, 2025H1 87/17/12, 2025H2 91/17/11, 2026H1 90/12/11, 2026H2 88/13/13.
Total: 1,655 rows, 177 distinct people in CSE (listing_rows: 0 entries without a quote).

The first run dropped 68 entries as `entries_without_quote`. They were 10 people WITH titles (groups: Faculty 7, Emeritus 1, Affiliated 2) in 2019-2026, not title-less or staff entries: their names or titles carry HTML entities in the feed (`&quot;`, `&#263;`, `&Uuml;`, `&#146;`) that the page text keeps, so the decoded quote did not match. The format now prints titles as the page does, decodes the name for `name_listed` and quotes the printed form (`quote_name`).

## Open years
No year is open. 2021H1/H2, 2018H2 and 2023H2 are PARTIAL rosters from the graduate catalog (below, `listing_gaps` keys 2018, 2021, 2023).

## Gap pass (2026-12-10, owner: no accepted gaps)
Open before: 2021H1, 2021H2 (and 2018H2, 2023H2 noted at stage 1). After: all four have a roster source but are PARTIAL (coverage check below); nothing UNRESOLVED.
- Step 1 (same page, other copies): CDX prefix `engineering.tamu.edu/profile` 2021-01..12 = 0 captures (no feed under any query string or per-department profile-data variant); `cse.tamu.edu` (host prefix) = 0; `/cse/profiles/index.html` has 12 monthly 200 captures in 2021 but is an empty script shell (cfprofiles JS, same as every year).
- Step 2: `/cse/research/areas/*.html` (e.g. algorithms-and-theory, 20210306) hold 19 profile links each only for that area; `/cse/profiles/<name>.html` person pages exist (about 60 in 2021). Not needed once step 3 worked.
- Step 3 (dated publication, edition-dated): the Texas A&M graduate catalog, Department of Computer Science and Engineering, `catalog.tamu.edu/graduate/colleges-schools-interdisciplinary/engineering/computer-science/`: the Faculty tab (div#facultycontainer) prints name, rank, department and degree. One edition per academic year at one URL; the edition is printed in the page. Captures read by the planner (all 200, `tamu_catalog_faculty`): 20181002214449 prints 2018-2019 (2018H2), 20210413140005 prints 2020-2021 (2021H1), 20211221215227 prints 2021-2022 (2021H2), 20231126213626 prints 2023-2024 (2023H2). The slot is limited to those half-years so each reads the capture of its own edition (the charter's `edition` setting of the profile-evidence branch is not needed).
  Distinct people per half: 2018H2 69, 2021H1 69, 2021H2 72, 2023H2 87 (catalog) against 93-95 in the adjacent feed halves (2020H2, 2022H1), which also list emeritus and affiliated faculty: the catalog lists the department's graduate faculty (ranks: ladder 58-63, lecturers 4-6, teaching 3-5, visiting 0-2 in 2021), so these halves are a faithful roster of those members but not of emeriti and affiliates. Titles are the printed `Rank Department` run of text. Format fixtures: `tests/test_tamu_listing_formats.py` (2 real captures).
- Coverage check (core = feed division Faculty, no emeriti, affiliates, adjunct, visiting; stable core = present in both adjacent halves; matched by surname and first initial): 2018H2 46 of 50 (92.0%); 2021H1 47 of 62 (75.8%); 2021H2 58 of 62 (93.5%); 2023H2 66 of 74 (89.2%). Below 95%, so PARTIAL. Missing: J. Huang and Mortazavi in every half, Lightfoot in three, plus Carlisle, Jafari, Ji, Kalantari, J. Kim, McGuire, Muzahid (2021H1 only), Quinn, Chamon, Hamilton, Kong, Veldt, Wade, Ahmed, Lupoli. The catalog lists graduate-faculty members.
- robots: `catalog.tamu.edu` live robots.txt (2026-12-10) and the archived one (capture 20210102050549, read by the kit): only `User-agent: *` with `/archives/`, `/admin/` etc. disallowed; no group names a Claude or anthropic crawler (D-0141). Only the current-edition URL (not under any Disallow) is read, and only through Wayback (host `catalog.tamu.edu`, wayback-only, `school_hosts.py tamu` run).
- Chain `tamu-gap-captures`: 32821181 (COMPLETED, `unplanned slot-halves: 0`), 32821182-32821184 (afterany spares).
- `listing_rows.py tamu` (overlay tree): 1,952 rows, 236 distinct people (was 1,655 / 177 before the catalog slot).

## Notes for stage 2
- The feed is college-wide: ECE (`electrical`), ISEN (`industrial`) and other units can be read from the same captures.
- `discover_listings.py --sample` flags the 2019 CSE profiles page as a challenge (a reCAPTCHA script tag); the feed and the 2016-2018 pages are unaffected.
- Stage 0 said the 2016-2022 pages lived at cse.tamu.edu; the archive shows engineering.tamu.edu/cse for 2016-2018 and no 200 capture of cse.tamu.edu.

## Owner questions
None new.

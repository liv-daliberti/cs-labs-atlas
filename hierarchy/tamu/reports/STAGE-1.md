# Texas A&M University (tamu): stage 1 report, 2026-12-10 (task TAMU-S1-1210)

Gate: `stage-gate tamu 0 1` passes. Roster years open: 1 (2021).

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
- 2021: no Wayback capture of the feed (index has 2020-07, then 2022-04); recorded in `listing_gaps`. 2018H2 and 2023H2 have no capture of their own; the year is covered by H1.
- 2016-2018 pages list Faculty only (no emeritus/affiliated groups).

## Notes for stage 2
- The feed is college-wide: ECE (`electrical`), ISEN (`industrial`) and other units can be read from the same captures.
- `discover_listings.py --sample` flags the 2019 CSE profiles page as a challenge (a reCAPTCHA script tag); the feed and the 2016-2018 pages are unaffected.
- Stage 0 said the 2016-2022 pages lived at cse.tamu.edu; the archive shows engineering.tamu.edu/cse for 2016-2018 and no 200 capture of cse.tamu.edu.

## Owner questions
None new.

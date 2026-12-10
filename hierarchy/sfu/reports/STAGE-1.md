# Simon Fraser University: stage 1 (sources and captures), 2026-12-10

Gate: `stage-gate sfu 0 1` passes (0 open; 5 reviewed gap years: 3 not applicable, 2 UNRESOLVED). Charter: `schools/sfu.toml`; formats: `tools/listing_formats.py` (`sfu_*`); fixtures: `tests/test_sfu_listing_formats.py`.

## Departments, slots and URL eras (stage 0's guesses were mostly wrong; all checked against CDX and archived pages)
| dept | slot | URL | from-to | format |
|---|---|---|---|---|
| CS (full) | CS faculty | www.sfu.ca/computing/people/faculty.html | 2016-2024-11 | sfu_cs_any |
| | | www.sfu.ca/fas/computing/people/faculty.html | 2024-12- | sfu_cs_any |
| ENSC (affiliated) | ENSC faculty | www.sfu.ca/engineering/faculty-and-staff/faculty.html | 2016-2024-10 | sfu_ensc_any2 |
| | | www.sfu.ca/fas/schools/engineering-science/faculty/ | 2024-11- | sfu_ensc_any2 |
| SIAT (affiliated) | SIAT faculty | www.sfu.ca/siat/people/faculty.html | 2016-2018 | sfu_siat_any |
| | | www.sfu.ca/siat/people/research-faculty.html | 2019- | sfu_siat_any |
| | SIAT teaching faculty | www.sfu.ca/siat/people/teaching-faculty.html | 2019- | sfu_siat_any |
| STAT (affiliated) | STAT faculty | www.stat.sfu.ca/people/faculty.html | 2016-2021-02 | sfu_stat_any |
| | | www.sfu.ca/stat-actsci/department/faculty/faculty-regular.html | 2021-03- | sfu_stat_any |

Corrections to stage 0: no CS capture exists at www.cs.sfu.ca; the CS page moved to /fas/computing/ in 2024-12 (not 2021). The legacy ENSC page (www.ensc.sfu.ca/people/faculty/, shown as www2.ensc in Wayback) is a frozen 2016 copy (40 identical rows 2016-2021) and was dropped; the real roster is www.sfu.ca/engineering/faculty-and-staff/faculty.html, found from the /engineering.html link in the 2020 and 2022 captures of www.sfu.ca/fas/schools-and-departments.html. SIAT has no separate legacy host in the archive. Not slotted by decision: emeriti, adjunct and former-faculty pages.

## Formats and fixtures
sfu_cs_text_h4 (2016-2024 `div.text` h4 "Name, Title"), sfu_clf_directory (SFU CLF cards 2021-: ENSC 2024-, STAT 2021-, CS 2024-12-; commented duplicate items ignored), sfu_ensc_people_text (2016-2024-10, split-link names joined), sfu_stat_tables (2016-2021, the table heading is the title), sfu_siat_any (three markups), dispatches sfu_cs_any / sfu_ensc_any2 / sfu_stat_any. Fixtures from real captures: CS 20160605, 20200503, 20240523, 20250624; ENSC 20160605, 20230530, 20241101; STAT 20160522, 20200812, 20240725; SIAT 20160531, 20200511, 20240416. No page is paged. Contact lines never read; fixtures carry no e-mail or phone. Old STAT and ENSC-legacy pages give no rank, so the table heading is the title.

## Chain
Links 32810739-32810744 (4 timed out and resumed), 32813719 (no-op, plan still old), 32813794 (after the ENSC/CS replan; 26 slot-halves fetched). `plan_fetch --check`: 0 unplanned. A false bot-challenge match: none.

## Rows (distinct people per year, listing_rows 2026-12-10; 3,897 rows)
| slot | 2016 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CS | 56 | 57 | 62 | 64 | 68 | 69 | 71 | 73 | 74 | 106 | 109 |
| ENSC | 39 | 37 | 36 | 38 | 37 | 37 | 31 | 32 | 30 | 53 | 54 |
| SIAT faculty | 33 | 34 | 34 | 26 | 31 | 32 | 34 | 35 | 38 | 33 | 32 |
| SIAT teaching | - | - | - | 8 | 8 | 8 | 8 | 8 | 8 | 10 | 8 |
| STAT | 31 | 32 | 55 | 57 | 62 | 66 | 26 | 27 | 28 | 28 | 27 |
Distinct people over the window: CS 148, ENSC 62, SIAT 57, STAT 78. Population breaks: CS 2025- includes the page's emeriti, adjunct and in-memoriam groups (the page's own division); STAT 2018-2021 include the old page's emeritus, associate and visiting tables, while 2022- (regular-faculty page only) does not; ENSC 2025- includes emeriti and adjuncts. Compare years within a slot, not across these breaks.

## Open years (owner rule: no accepted gaps)
- SIAT teaching faculty 2016-2018: NOT APPLICABLE (page exists from 2019-01; lecturers are on the combined page).
- STAT 2019H1 and 2024H1: **UNRESOLVED**. Full ladder log in `listing_gaps` of the STAT department. Summary: no 200 capture of any roster form in those half-years (bare and www hosts checked); the Spring 2019 SFU Calendar's "faculty members" entry only links back to the STAT page; 2024H1 only has limited-term, visiting and adjunct pages plus per-person profile pages; neighbouring rosters differ by 2 and 1 names.
- ENSC 2020, 2022-2023 and CS 2025-26: resolved by the new ENSC URL and the CS dispatch format.

## Robots (D-0141)
www.sfu.ca is live. The only wayback-only host in use is www.stat.sfu.ca (live robots.txt 403): exact-URL and prefix CDX find no archived robots.txt at all for 2016-2021, so none names our crawler. www.cs.sfu.ca, www.ensc.sfu.ca and www.siat.sfu.ca are no longer used by any era. No host use changed.

## Owner questions and tooling
1. STAT 2019H1 and 2024H1 are UNRESOLVED. To close them a profile-page capture mode is needed (per-person profile pages dated inside the half-year, for people in adjacent years; 2024H1 profile captures exist 2024-02..05). Recommend building it only if the gate stays strict on these two half-years; the adjacent rosters differ by one or two names.
2. SFU Calendar editions carry a faculty list only through links back to the department site; nothing to adopt.

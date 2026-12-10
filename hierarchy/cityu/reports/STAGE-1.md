# City University of Hong Kong (cityu) stage 1 - 2026-12-10 (claude-cityu-s1-1210, task CITYU-S1-1210)

Gate: `stage-gate cityu 0 1` pass, run through an overlay code root (`tools/overlay_root.py`, `CS_ATLAS_SCHOOLS_TREE=<overlay>/school-data`) so the branch's reviewed manifest was visible; roster_years_open prints 0 because 2019 has one ok half, but 2019 H1 is UNRESOLVED (below).

## Departments and slots
CS (Department of Computer Science): one slot, "CS academic staff". EE, SDS, IS and MA are affiliated units (stage 2), no slots. Teaching staff (Instructors; 3 people in 2016), honorary and adjunct pages are separate pages, left out (coordinator accepted).
Stage 0 correction: the 2016 header of the CS site reads "College of Science and Engineering" as parent; the College of Computing rename is not evidenced in any page read here.

## URL eras (exact-URL CDX, www.cs.cityu.edu.hk, found from the People menu of the 2016 and 2020 homepages)
| era | URL | captures | format |
|---|---|---|---|
| 20160101-20220131 | /people/academic_staff.html | 44, 20160121..20211020 | cityu_cs_any -> cityu_cs_old |
| 20220201-20261231 | /people/academic-staff (Drupal) | 26, 20220425..20260212 | cityu_cs_any -> cityu_cs_cards |
Fixtures: tests/test_cityu_listing_formats.py (first 3 entries of captures 20160529, 20200515, 20240604). Whole captures parsed to 36, 40, 45 entries equal to their entry markers. No pager.

## Chain
32814015..32814020 (link 1 timed out and resumed; link 2 completed, 0 unplanned slot-halves).

## Rows (listing_rows: 894 rows, 84 distinct CS people in 2016-2026, honorific split and Chinese names checked)
Rows per half-year (H1/H2): 2016 36/35, 2017 37/37, 2018 37/38, 2019 none/40, 2020 40/41, 2021 41/43, 2022 43/43, 2023 44/43, 2024 45/47, 2025 49/51, 2026 52/52 (2026 H2 = live).
Distinct names per year: 2016 36, 2017 38, 2018 38, 2019 40, 2020 41, 2021 46, 2022 47, 2023 46, 2024 49, 2025 53, 2026 52. Honorific (Prof/Dr) is split off name_listed and kept in quote_name; the Chinese name stays after the Latin name ("JIA, Xiaohua <Chinese>"); titles are the page's own position line.

## 2026 H2 (live)
Live robots of www.cs.cityu.edu.hk re-read 2026-12-10: only `sogouspider` and `Sogou web spider` are disallowed; no group names our crawler (D-0141); Crawl-delay none stated (the tool used 2 s). `https://www.cs.cityu.edu.hk/people/academic-staff` fetched once via `school_web.live`, HTTP 200, sha256 5b7f00c0...458a, 52 person cards = 52 parsed, saved 2026-12-10T14:55:13. Reviewed manifest hierarchy/cityu/reviewed/live-listing-sources.json (complete, expected 52). Rows 2026 H2: 52 (source_kind live).

## 2019 H1: UNRESOLVED (ladder log)
1. Same page, other copies: CDX of /people/academic_staff.html (bare/www/:80 forms merged by the exact-URL index) has no capture between 20180807 and 20190716; `?lang=en`, `/people`, `/people/` have no 200 capture at all.
2. Other CS pages: research_groups, research_areas, research_staff, the_department show the same hole (nothing between mid-2018 and 20190716). The only 2019 H1 capture of the CS site is the homepage 20190605: it has menu links only, no roster. www.cityu.edu.hk/cse (College of Science and Engineering) has 2019 H1 captures but is a landing page; /cse/people has no 200 capture.
3, 4. No dated catalogue/annual report or JSON endpoint searched beyond the above (none linked from the pages read).
5. Partial roster is possible but needs tooling: per-person profile pages dated Jan-Jun 2019 exist (www6.cityu.edu.hk/stfprofile/csjia.htm, cshswong.htm, cssamk.htm all have 2019 H1 captures; the CS-hosted profile cship.html does not). Of the 43 profile links on the 2018 H2 and 2019 H2 rosters, 25 are on www6.cityu.edu.hk/stfprofile/ and 17 on www.cs.cityu.edu.hk/profile/ (not checked individually: Wayback runs about 5 min per CDX query). No importer turns profile pages into roster rows, so none was built. Recorded in `listing_gaps` (2019).

## Wayback robots
No Wayback-only host was used for a roster (www.cityu.edu.hk CDX only for the /cse landing probe; its stage-0 robots allow, no AI group).

## Open years
CS 2019 H1 (UNRESOLVED). All other half-years covered; the one source hole is an archive crawl gap of the whole CS site.

## New reviewed files
hierarchy/cityu/reviewed/live-listing-sources.json (new on this branch).

## Owner questions
1. 2019 H1: build a profile-page importer for a partial roster (step 5), or accept the Wayback gap? Recommendation: build it only if 2019 is a decisive year for the study (2019 H2 and 2018 H2 rosters differ by 2 people, so the gap is small).
2. College of Computing: formation date not evidenced on this site; resolve at stage 2 from the department's own pages.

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

## 2019 H1: PARTIAL (2 of 43 people) + UNRESOLVED remainder (ladder log)
1. Same page, other copies: CDX of /people/academic_staff.html (bare/www/:80 forms merged by the exact-URL index) has no capture between 20180807 and 20190716; `?lang=en`, `/people`, `/people/` have no 200 capture at all.
2. Other CS pages: research_groups, research_areas, research_staff, the_department show the same hole (nothing between mid-2018 and 20190716). The only 2019 H1 capture of the CS site is the homepage 20190605: it has menu links only, no roster. www.cityu.edu.hk/cse (College of Science and Engineering) has 2019 H1 captures but is a landing page; /cse/people has no 200 capture.
3, 4. No dated catalogue/annual report or JSON endpoint searched beyond the above (none linked from the pages read).
5. Second pass 2026-12-10 (owner: no accepted gaps): `[departments.profile_evidence]` (halves 2019H1, adjacent 2018H2 and 2019H2, format `cityu_staff_profile` appended to tools/profile_formats.py, fixture tests/test_cityu_profile_format.py cut from the stored 2019-04-02 and 2018-07-30 captures). 43 adjacent-roster people with profile links; 2 have no link (`nourl`). Robots read before any request: live robots of www6.cityu.edu.hk and www.cs.cityu.edu.hk (200, no group of ours), latest archived (2026-05 and 2026-05) and archived 2019 (www.cs 20190404173913, www6 via www.cityu.edu.hk 20191006034307): none names our crawler (D-0141). Result: 20 people have no 200 capture of their profile URL inside 2019H1; 21 have one. Only 2 pass the shared checks (HANCKE, NUTANONG; the page's own name and title are the evidence): **2019H1 is PARTIAL, 2 of 43**. The other 19 captures are stored but unusable by the tool: the www6 template prints the family name first without a comma ('Prof. JIA Xiaohua'), so no verbatim name is both quotable and accepted by `same_person` with the given-first name (a family-only name would create junk census rows, so the format returns None). Gate: roster_years_open 0 (year level, as before), `profile_evidence_halves`: CS 2019H1 partial 2 of 43; roster_years_partial 0 (2019 has an ok half). Requests spent: 19 + 11 = 30 web.archive.org (budget 120), plus 4 for format samples and robots/CDX probes.
   Tool gap (report, not edited): accept an all-caps family-first printed name in `profile_formats.same_person`, or let a format return a separate `quote_name`; a re-run then costs 0 requests (captures and CDX are stored) and would lift 2019H1 from 2 to about 21 of 43.

## Wayback robots
No Wayback-only host was used for a roster (www.cityu.edu.hk CDX only for the /cse landing probe; its stage-0 robots allow, no AI group).

## Open years
CS 2019 H1 (PARTIAL 2 of 43, remainder UNRESOLVED). All other half-years covered; the one source hole is an archive crawl gap of the whole CS site.

## New reviewed files
hierarchy/cityu/reviewed/live-listing-sources.json (new on this branch).

## Owner questions
1. 2019 H1 stays PARTIAL (2 of 43). Recommendation: approve the one-line tool change above (family-first names in same_person) and re-run for free; otherwise the half-year remains UNRESOLVED with 2 of 43 evidenced.
2. College of Computing: formation date not evidenced on this site; resolve at stage 2 from the department's own pages.

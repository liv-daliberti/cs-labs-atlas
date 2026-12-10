# Imperial College London: stage 1 (sources and captures), 2026-12-10

Branch `agent/imperial-s1`. Gate: `bin/atlas stage-gate imperial 0 1` PASS (stage 0 still passes; 1 department, 0 reviewed gap years, `roster_years_open` 0).

## Departments and slots
- Computing (COMP, full): one slot `main`, three URL windows in two eras, all read by `imperial_computing_any`. EEE and Mathematics stay affiliated units (stage-2 listings); no slots.
- URL eras:
  - 2016-01..2017-11: `www.imperial.ac.uk/computing/people/photos/academic/`, found from the "Photo lists > Academic staff" link in the 2016-06-01 and 2017-06-03 captures of `/computing/`. Tabbed tables, one per rank (Professors, Readers, Senior Lecturers, Lecturers, Fellows, Emeritus Professors). 21 CDX captures.
  - 2017-12..2026: `www.imperial.ac.uk/computing/people/academic-staff/` (charter URL; first 200 capture 2017-12-02, 50 captures to 2026-02-18). One non-paged `ul.people.list`.
  - The 2016-2017 "Alphabetical lists > Academic staff" page is an iframe to a `www.doc.ic.ac.uk/project/2012/wmproject2013/WebMock/People/academic.php` page with no archived 200 capture, so it is not a source. The `engineering/departments/computing/...` paths never have a 200 capture.
  - The current-URL era is split into two windows (2017-12..2019-02 and 2019-05..2026) because the 2019-03 and 2019-04 captures of it fetch as HTTP 301 although the index lists them 200, and `plan_fetch` tries only two captures per half-year.

## Formats and fixtures
`imperial_computing_photos_tabs` (tab heading is the title, honorific removed from the name, contacts and roles dropped), `imperial_computing_people_list` (name + job title), dispatch `imperial_computing_any`. Fixture tests in `tests/test_imperial_listing_formats.py` (6 tests, real excerpts, contact data replaced). Charter `rank_words.ladder` accepts plural tab headings. Neither era is paged.

## Chain and rows
Chain 32809626..32809631 (link 1 planned every slot-half), then 32810115 (replan of the three unusable/nocapture rows) and 32810125 (after the window split). `plan_fetch --check`: 0 unplanned.
`listing_rows`: 1,403 rows, 117 distinct printed names. People per half-year: 2016 71/72, 2017 73/73, 2018 69/69, 2019 73/72, 2020 71/69, 2021 70/74, 2022 70/70, 2023 72/70, 2024 66/66, 2025 H1 69, 2026 H1 64 (0 truncated titles). Ranks: ladder 1,253, other 92 (mostly "Fellows"), emeritus 21, research 18, teaching 18, visiting 1.

## Open half-years
2025 H2 and 2026 H2: `nocapture`, no archived 200 capture of the listing after 2026-02-18 (CDX). Each year has its H1 roster, so no department-year is open and no `listing_gaps` entry is needed.

## Notes for stage 2
- Teaching Fellows, Research and Support staff are separate pages, not in any slot. 2016-2017 "Fellows" tab = research fellows.
- Stage 0 claimed old `/engineering/departments/computing/...` paths redirect to `/computing/`; the archive shows the department's pages are keyed under `/computing/` and the engineering alias has no 200 captures.
- Wayback quirk: some CDX-200 timestamps fetch as 301 (2016-06/09/10, 2019-03/04). Suggested shared fix: `discover_listings --sample` and `plan_fetch` should fall through to further captures instead of stopping at the nearest or at two.

## Owner questions
None.

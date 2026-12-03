# University of California, Los Angeles: stage 1 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

4 departments have roster evidence. Parsed roster observations: 3,233; distinct printed names: 417. These are source observations, not admitted PI counts. 0 partial/uncovered department-years remain open under the 2026-11-17 correctness gate. No historical appointment or complete year is inferred from a current roster.

| Department | Roster evidence | Partial/uncovered years still open |
| --- | --- | --- |
| CS | yes | none |
| ECE | yes | none |
| STAT | yes | none |
| MATH | yes | none |

Reviewed manifests: `hierarchy/ucla/reviewed/bulletin-listing-sources.json`.

All current receipts retain actual capture dates, original hashes and literal role quotes. Rendered rosters retain both the raw HTTP-200 original and settled DOM.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# UCLA stage 1 (2026-12-02, updated 2026-12-03): gate PASS (reviewed manifest on the branch; run through the overlay)

Roster source (D-0109): the Registrar's annual General Catalog PDFs, because www.cs.ucla.edu, www.ee.ucla.edu, www.mae.ucla.edu and
www.bioeng.ucla.edu name ClaudeBot with `Disallow: /` (use = none, live and Wayback). samueli.ucla.edu has no usable roster: `search-faculty/`
is a JavaScript search (2019 and 2023 captures hold no names) and `seas_department/*` has 1-2 captures, from 2025-26.

- `tools/ucla_catalog_listings.py fetch`: each archive PDF once through `school_web.live` (robots checked; `registrar.ucla.edu/portals/50/.../*.pdf` answers
  302 to `/file/<uuid>` on the same host, whose path robots.txt allows; both URLs stored in `school-captures.sqlite`). Editions 2016-17 .. 2021-22 (the archive stops there).
- `build`: pdftotext -raw, department chapter heading (wrapped over up to three lines) to "Scope and Objectives"/"Overview", one entry per "Name, PhD" line;
  writes `hierarchy/ucla/reviewed/bulletin-listing-sources.json` (url, target, sha256, academic edition, PDF creation date, verbatim section text per department).
  Rows are checked against the stored PDF bytes at every `listing_rows.py` run (`verified_sections`). 0 unread lines in all 24 sections.
- An edition covers the calendar year its academic year starts in (observation = the PDF's creation date); it proves no appointment dates.
- Hook: `ucla_catalog_listing_coverage` / `ucla_catalog_person_rows` in `tools/listing_rows.py`; fixture tests `tests/test_ucla_catalog_listings.py`.

2022-2026 (follow-up 2026-12-03): the General Catalog site catalog.registrar.ucla.edu (robots `Allow: /`, no challenge) renders each department's
`/browse/Departments/<Dept>/Faculty-Roster?siteYear=YYYY` page by JavaScript (CourseLoop; h2.faculty rank headings + ul items). Rendered with `tools/js_render_capture.py`
(Slurm, Firefox/Selenium; 24 pages, DOM and raw HTML stored in the `js_render` table of school-captures.sqlite), parsed by `ucla_catalog_listings.parse_dom`, and
listed in the same reviewed manifest (`kind = catalog_html`, DOM sha256 and fetch time; re-verified at every run). Editions 2022-23 .. 2026-27 for CS, ECE, STAT, MATH:
0 unread items; 2026-27 is the page without `siteYear` (`siteYear=2026` answers an empty page); STAT 2022-23 is the `Statistics` slug (the department was renamed Statistics and Data Science in 2023-24).
The pages print no publication date, so rows carry `observed = "YYYY academic year"` (the edition's start year), not an invented day.

Departments: CS (full), ECE, STAT (Statistics and Data Science), MATH (all affiliated, per the ECE precedent). Rows 3,233; people CS 116, ECE 131, STAT 79, MATH 126.
Open years: none (2016-2026 all covered; `listing_gaps` removed). `atlas stage-gate ucla 1`: PASS, 4 departments, 0 open, 0 reviewed gap years.

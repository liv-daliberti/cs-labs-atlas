# UCLA stage 1 (2026-12-02): gate PASS (run from the worktree; the reviewed manifest exists only on branch agent/ucla-onboard)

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

Departments: CS (full), ECE, STAT (Statistics and Data Science), MATH (all affiliated, per the ECE precedent). Rows 1,741; people CS 87, ECE 103, STAT 62, MATH 105.
Open years (not waived): 2022-2026 for all four. The General Catalog from 2022-23 (catalog.registrar.ucla.edu) loads faculty rosters by JavaScript (none in the page
HTML of `/major/2024/COMPUTERSCIENCEMSPHD`); a Selenium render of the per-year department pages is the remaining route (owner rule 2026-11-10 allows it).
`atlas stage-gate ucla 1`: PASS, 4 departments, 0 open, 20 reviewed gap years.

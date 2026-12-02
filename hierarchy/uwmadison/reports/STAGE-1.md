# UW-Madison stage 1 (2026-12-02): gate PASS

Departments (all coverage full): CS, ECE, STAT, ISYE, INFO. Affiliated units (10, discovery): MATH, BMI, ME, BME, CBE, CEE, PHYS, ECON, GEOG, COMMARTS.
Charter slots: 13 department slots (URL eras below); formats in `tools/listing_formats.py` with fixture tests `tests/test_uwmadison_listing_formats.py`
(`uwmadison_cs_any`, `uwmadison_engr_directory`, `uwmadison_stat_directory`, `uwmadison_ischool_members`, `uwmadison_slis_paragraphs`).

URL eras found by exact-URL CDX (200 captures):
- CS: /people/faculty/ 2016-2023H1 (Drupal 7 list to ~2019-20, WordPress cards after; Drupal era also has /affiliate-faculty and /emeritus-faculty); /people/faculty-2/ 2023H2-2026 (the 2025 capture is server-rendered, 124 people; the LIVE page is a JS shell fed by wp-json).
- ECE: directory.engr.wisc.edu/ece/faculty/ 2016, 2019H2-2025H1; /ece/ 2017H2-2026. Open: 2017H1, 2018H1, 2019H1.
- ISYE: /ie/faculty 2016, 2019H2-2025H1; /ie/ 2019-2026. Open: 2017, 2018.
- STAT: www.stat.wisc.edu/faculty-directory 2016-2018 (Drupal 7, no ranks: group used as title); stat.wisc.edu/people-main-faculty/ 2019H2-2026. Open: 2019H1; the WordPress main page lists faculty and emeriti only, affiliates/teaching on /staff/ (slot added, unsampled).
- INFO: slis.wisc.edu/faculty-staff.htm 2016H1 only; ischool.wisc.edu/faculty-staff-directory/ 2017H2, 2019-2023H1; /people/faculty-staff-affiliate-emeriti/ 2023-2026. Open: 2016H2, 2017H1, 2018.
Job: `atlas stage-gateJobs: captures 32694298 (first pass: ok 72, nocapture 73, unusable 53), then three format fixes (multi-site readers `uwmadison_info_any`, `uwmadison_stat_any`;
title-less Drupal CS lists; the Statistics /staff/ slot dropped because it lists administrative staff only) and `replan.py` for the unusable slots; recapture 32697380 (12 s, cache).
Final plan (slot-halves): ok 107, nocapture 66, unusable 3. `plan_fetch.py uwmadison --check`: 0 unplanned. `listing_rows.py`: 6,486 rows; people per department CS 174, ECE 265, INFO 90, ISYE 152, STAT 66 (every category, courtesy and emeritus included).
`atlas stage-gate uwmadison 1`: PASS, 5 departments, 0 open, roster_coverage open years: none beyond the reviewed gaps below.

Open half-years (not waived; the stage-1 gate checks correctness, not completeness):
- 2026H2 for CS, STAT and INFO: the archived late-2026 pages are the new UW React people listing with no names in the HTML (parses 0 entries); the 2026H1 captures are fine. A live wp-json supplement (live-listing-sources.json) would need that reviewed file landed first; not built.
- ECE 2017H1, 2018H1, 2019H1; STAT 2019H1; INFO 2016H2 and 2017H1: no archived capture (the year is covered by its other half).
- ISYE 2017 and 2018, INFO 2018: whole years; recorded as `listing_gaps` in the charter with the CDX search.
- CS Drupal-era affiliate and emeritus pages exist only 2016-2018; later years come from the single WordPress 'all faculty' page.
Trap check: one finding, the labpage capture stores (stage 3 input), not stage 1.

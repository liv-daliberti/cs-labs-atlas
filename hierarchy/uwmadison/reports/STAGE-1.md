# UW-Madison stage 1 (interim, 2026-12-02): captures still running

Departments (all coverage full): CS, ECE, STAT, ISYE, INFO. Affiliated units (10, discovery): MATH, BMI, ME, BME, CBE, CEE, PHYS, ECON, GEOG, COMMARTS.
Charter slots: 13 department slots (URL eras below); formats in `tools/listing_formats.py` with fixture tests `tests/test_uwmadison_listing_formats.py`
(`uwmadison_cs_any`, `uwmadison_engr_directory`, `uwmadison_stat_directory`, `uwmadison_ischool_members`, `uwmadison_slis_paragraphs`).

URL eras found by exact-URL CDX (200 captures):
- CS: /people/faculty/ 2016-2023H1 (Drupal 7 list to ~2019-20, WordPress cards after; Drupal era also has /affiliate-faculty and /emeritus-faculty); /people/faculty-2/ 2023H2-2026 (the 2025 capture is server-rendered, 124 people; the LIVE page is a JS shell fed by wp-json).
- ECE: directory.engr.wisc.edu/ece/faculty/ 2016, 2019H2-2025H1; /ece/ 2017H2-2026. Open: 2017H1, 2018H1, 2019H1.
- ISYE: /ie/faculty 2016, 2019H2-2025H1; /ie/ 2019-2026. Open: 2017, 2018.
- STAT: www.stat.wisc.edu/faculty-directory 2016-2018 (Drupal 7, no ranks: group used as title); stat.wisc.edu/people-main-faculty/ 2019H2-2026. Open: 2019H1; the WordPress main page lists faculty and emeriti only, affiliates/teaching on /staff/ (slot added, unsampled).
- INFO: slis.wisc.edu/faculty-staff.htm 2016H1 only; ischool.wisc.edu/faculty-staff-directory/ 2017H2, 2019-2023H1; /people/faculty-staff-affiliate-emeriti/ 2023-2026. Open: 2016H2, 2017H1, 2018.
Job: `atlas stage-gate uwmadison 1 --run --submit --from-worktree` queued Slurm 32694298 (cs-stage1-uwmadison-captures, run_school.sh, 12 h); about 16 captures in the first 25 min behind the shared 6 s Wayback slot, roughly 10 h expected.
The rows step (`tools/listing_rows.py uwmadison`) waits for it; then `atlas stage-gate uwmadison 1`, record `listing_gaps` for the open years above.

# The University of Edinburgh (edinburgh), stage 1: sources and captures

Date: 2026-12-03. Branch `agent/edinburgh-onboard` (not landed). Gate: `bin/atlas stage-gate edinburgh 1` **PASS** (1 department, 4 reviewed gap years, `roster_years_open` 1).

## Sources
- Informatics (INF, full): the School's staff directory is school-wide, so one department covers ICSA/IANC/ILCC/LFCS/IPAB/CISA. Two URL eras in one slot `main`, both read by `edinburgh_inf_any`:
  - www.ed.ac.uk/informatics/people/academic, 2016-01..2024-11: names-only `div.inf-people` list (format `edinburgh_inf_people_list`; the entry carries only the literal title 'Academic', no rank).
  - people.inf.ed.ac.uk/academic.html, 2024-12..: `table.infotab` with Name | Position (format `edinburgh_inf_infotab`; ranks Reader, Lecturer, Chair, Chancellor's Fellow, University Tutor ... read from Position).
  - Both hosts challenge the project fetcher, so every capture is Wayback. The legacy www.inf.ed.ac.uk/people/ URLs never have a 200 capture (they were 301s); the 2016 'staff' pages are per-person.
- Charter [census].rank_words: UK ladder = professor, chair, personal chair, reader, senior lecturer, lecturer, Chancellor's Fellow; teaching = University Tutor, teaching fellow, professor of practice; honorary = adjunct.
- Affiliated units (Engineering, Mathematics) carry stage-2 unit listings only; eng.ed.ac.uk/about/people lists every person including students (live host), webhomes.maths.ed.ac.uk is robots-disallowed (wayback-only). Bayes Centre and EFI have no list page (discovery only). The Honorary, Visiting and Research staff lists exist in the archive (honorary: 32 captures 2016-2024) but are not faculty and were not captured.

## Numbers
- Formats: 2 (+1 combined), fixture tests `tests/test_listing_formats_edinburgh.py` (4 tests, real excerpts).
- Captures: Slurm chain 32705817 (50 min, 17 half-years captured) -> 32705818 -> 32705819; the 2025-2026 captures were first marked unusable (slot took the first era's format), fixed by the combined format + `replan.py edinburgh main unusable`, then re-read from stored captures with no refetch. `plan_fetch.py edinburgh --check`: nothing unplanned.
- `listing_rows.py edinburgh`: 2,479 rows, 274 distinct people in INF; 100 (2016H1) rising to ~155-170 per half-year; 0 truncated titles.
- Coverage: 17 of 21 half-years. Open (reviewed `listing_gaps`): 2018 H1+H2 and 2019 H1, 2020 H1 (no archived 200 capture of the academic list 2017-09..2019-07 and 2019-09..2020-08; exact-URL CDX in both slash forms and 7 alternative URLs searched), 2026 H2 (last capture 2026-04).

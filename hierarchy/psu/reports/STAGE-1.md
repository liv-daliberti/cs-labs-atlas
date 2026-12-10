# Penn State (psu), stage 1: sources and captures

Date 2026-12-10. Branch `agent/psu-s1`. Task PSU-S1-1210. Gates: `bin/atlas stage-gate psu 0 1` both PASS (stage 1: 1 department, `roster_years_open` 0, 1 reviewed gap year).

## Departments and slots
- EECS (School of Electrical Engineering and Computer Science, `coverage = "full"`): one slot, "EECS faculty and staff directory", `www.eecs.psu.edu/departments/faculty-staff-list.aspx`, 2016-2026.
- Stage 0 assumed EECS was formed in 2023 from a separate CSE department. Wrong: the School of EECS existed throughout the window and one directory page lists the whole school (CSE and EE faculty plus staff, all letters on one page, not paged). The CSE slot was removed.
- `www.cse.psu.edu` (`/people/faculty/`, `/people/`, `/`): no 200 capture (exact-URL CDX, 2026-12-10). Other variants (`/faculty`, `/people.html`, ...) got Wayback 503 and are unresolved; they are probably empty.
- IST and EE stay `[[affiliated_units]]` (stage 2); the EE half is already inside the EECS roster.

## URL eras, formats, fixtures
- One URL, 95 CDX captures 20160103..20261204. Two templates, one dispatch format `psu_eecs_directory_any` (set on the slot):
  - 2016-17 (`psu_eecs_directory_2016`): `div#individual_text`, `h3 a` name, `p.title`, CSE/EE unit lines kept as `division`.
  - 2018-2026 (`psu_eecs_directory_cards`): `div.results-individual-revised`, `p.name`, `p.title`; no unit line.
- Rows kept only when the page's own title names professor, lecturer, instructor, department head (not "administrative assistant"), dean or director of the school; staff are dropped.
- Fixtures: `tests/test_psu_listing_formats.py` (real captures 20160601, 20180605, 20240604; contacts scrubbed). 11 samples across 2016-2026 parse 84-114 entries, none paged, no truncated titles.

## Captures
- Chain 32807418-32807423 (all COMPLETED); `plan_fetch.py psu --check`: 0 unplanned slot-halves. 21 captures parsed (every half-year except 2020H1).

## Rows and people
- 2144 rows, 257 distinct people (census-style merge). Distinct listed names per year: 2016 91, 2017 161, 2018 102, 2019 102, 2020 101, 2021 111, 2022 113, 2023 115, 2024 115, 2025 116, 2026 120.
- 2017 and 2016 counts are inflated: 2016 and 2017H1 list names in upper case, 2017H2 onwards in mixed case, so the same person is two strings until stage 2 merges case variants.
- CSE spot checks present in every year: Kandemir, Madduri, Sencun Zhu; Giles 2016-2024, Jaeger 2016-2023, Acharya 2016 (director). Division (CSE/EE) is recorded only for 2016-17; from 2018 CSE and EE faculty cannot be separated from the listing.

## Open years
- 2020H1: no archived 200 capture (CDX has none in 2020-01..06). Recorded in `listing_gaps` (key 2020). 2020H2 is complete. 2019H1 does have a capture (2019-05-02).

## Reviewed files
- None new.

## Owner questions
- None new. Stage 0 questions (Commonwealth campuses, ARL, IST affiliated, Hershey) stand.

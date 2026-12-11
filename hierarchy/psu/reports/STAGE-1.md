# Penn State (psu), stage 1: sources and captures

Date 2026-12-10. Branch `agent/psu-s1`. Task PSU-S1-1210. Gates: `bin/atlas stage-gate psu 0 1` both PASS (stage 1: 1 department, `roster_years_open` 0, 1 reviewed gap year at stage 1; 0 after the gap pass of 2026-12-10, branch `agent/psu-s1gap`, below).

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
None (2026-12-10 gap pass).

## Gap pass (2026-12-10, owner: no accepted gaps)
Open before: 2020H1. After: covered; nothing UNRESOLVED.
- Step 1: faculty-staff-list.aspx has no 200 capture in 2020-01..06 (every capture that half is a 302 of the `:80` URL; no other query form or trailing variant has a 200). Prefix CDX (collapse=urlkey) of `eecs.psu.edu/` for 2020-01..06 lists the site crawl of 2020-02-01.
- Step 2 (other department pages of that year): that crawl holds `departments/cse-faculty-list.aspx` and `departments/ee-faculty-list.aspx` (200, 20200201002809 and 20200201002805), the two department faculty lists behind the directory; same card markup, so `psu_eecs_directory_any` reads them unchanged (fixture: `tests/test_psu_listing_formats.py`, cards cut from those captures with contact lines removed). 54 CSE and 51 EE cards, 98 distinct names after the people listed in both. Two new slots limited to 2020H1: `EECS CSE faculty list (2020H1)` and `EECS EE faculty list (2020H1)`; the directory slot is split so it covers 2016-2019 and 2020H2-2026.
  Also in that crawl and deliberately not read: adjunct (7), emeritus (24) and the two staff lists; the directory slot lists neither emeriti nor adjuncts.
  Comparison with the directory page: 98 names in the two lists against 94 on the directory pages of 2019-05 and 2020-08; 7 names of the lists are absent from the 2020-08 directory (Tucker, Heller, Conejo-Lopez, Kang, Irwin, N. Zhang, Narayanan) and 3 of the directory are absent from the lists (Welch, Murzabulatov, R. Zhang, who arrive later). Distinct names per half by observed date: 2019H1 94, 2019H2 97, 2020H1 98, 2020H2 101, 2021H1 104.
- Steps 3-5 not needed. (The Graduate Bulletin faculty list is a link to a live Graduate School page, not a dated list.)
- robots: no new host. `www.eecs.psu.edu` live robots.txt is HTTP 404 (none); archived robots.txt: CDX has no capture in 2020-01..06 (nothing names any crawler). No group names a Claude or anthropic crawler (D-0141).
- Chain `psu-gap-captures`: 32821200 (COMPLETED, `unplanned slot-halves: 0`), 32821201, 32821202 (afterany spares). `listing_rows.py psu` on an overlay tree: 2,249 rows, 259 distinct people (2,144 / 257 before).

## Reviewed files
- None new.

## Owner questions
- None new. Stage 0 questions (Commonwealth campuses, ARL, IST affiliated, Hershey) stand.

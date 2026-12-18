# UC Santa Cruz stage 4 (D-0187), department-first pass 2026-12-18 (UCSC-S4DEPT-1218)

Start: gate 4 open 28, every item "no period, listing years [...]" (28 PIs, 117 PIs in the gate in all). End: open 0, 117 PIs on contiguous
listings (gate4_wt.py on this branch). Nothing is bridged, interpolated or marked searched_no_source.

## Why the 28 were open
Every PI was listed in the stored school-directory captures of 2016, 2017, 2019, 2020 and 2026 only. The stage-1 plan reads only the CSE slot for
2018 and 2021-2025, so the other home departments (Computational Media, Applied Mathematics, Statistics, ECE, Technology Management, Biomolecular
Engineering) had no roster copy for those years although the same pages were stored. The holes are 2018 (25 PIs), 2019-2020 (Smith, Whittaker,
H. Lee) and 2021-2025 (17 PIs still listed in 2026). The PIs listed only to 2020 (Haussler, Whitehead, Mateas, Kang, Draper, Friedman,
Friedlander, Forbes, Halder, Takayama) have a gap only in 2018: the span rule ends at the last listing year, so 2021-2025 is not a gap for them and
no period was written. (Their later catalog entries show most of them still at UCSC, e.g. Mateas and Haussler, with Friedlander, Friedman,
Kang and Whittaker emeritus from 2022-23 on; an end year would need a dated retirement statement, D-0148, and none is needed to pass the gate.)

## Round 1, department level (done first)
1. Stored captures read as rosters (stage-1 stores, schools/ucsc/listings/raw/captures.sqlite and raw/school-captures.sqlite), every PI looked up by name:
   - Baskin School directory www.soe.ucsc.edu/people/faculty, mementos 2018-12-13 (sha e6cfc803), 2019-09-17 (d6736068), 2020-08-13 (ff96df58), 2021-04-11 (a9e3314e):
     one page lists every school department, so one capture closes a department-year for all its PIs.
   - engineering.ucsc.edu department /people landing pages (AM, CM, ECE, Statistics, stored 2022-05..08) list only chairs, directors and advisors without a
     professor title for most PIs: read, not used.
2. CDX through the kit (one Wayback stream, 2018-2025, monthly collapse) of the department rosters and their URL variants:
   engineering.ucsc.edu/departments/{applied-mathematics,computational-media,electrical-and-computer-engineering,statistics,biomolecular-engineering}/{people,faculty}
   (16-20 /people mementos each and 1-3 /faculty mementos each, all 2021-10 or later; /people is the leadership landing page, /faculty only 2021-2022),
   engineering.ucsc.edu/people (48), engineering.ucsc.edu/people/faculty (25 mementos 2021-08 to 2025-09), engineering.ucsc.edu/faculty (0),
   www.soe.ucsc.edu/people/faculty (13, 2018-12 to 2021-06). The Baskin faculty directory engineering.ucsc.edu/people/faculty is the one all-department roster:
   mementos read for 2022 (2022-06-25 19:31 UTC, sha ea42ab6d, full) and 2025 (2025-05-21, sha 9313a404, 23 of the PIs on the part the archive kept);
   the 2023-05-28 (f7ce13b7) and 2024-05-29 (028b0857) mementos are cut at 1 MiB and show 4 and 2 of the PIs, so they close nothing and are not cited.
3. UCSC General Catalog "Teaching and Administrative Staff > UCSC Faculty" editions (catalog.ucsc.edu, dated by the printed "faculty titles verified as of"
   line on the parent page; live copies of past editions, robots: * group disallows /sitecore/ only): 2022-23 (verified 2022-06-24), 2023-24 (2023-06-23),
   2025-26 (2025-06-25); read and stored but not needed: 2020-21, 2021-22, 2024-25 (its parent page repeats the 2023-24 verification text). By D-0197(1)
   an edition proves each calendar year its academic year touches: 2023-24 is cited for 2023 and 2024.
   2018 for the two PIs the 2018-12 directory does not list: the registrar's 2017-18 General Catalog PDF (Teaching Staff, verified 2017-07-31), read with pdftotext:
   Takayama "(2016) Acting Associate Professor, Psychology" and Whittaker "(2011) Professor, Psychology" (the census already reads their 2017 catalog rows under Psychology).

## Sources per year (PI-years closed: 115 for 28 PIs)
| year | PI-years | source |
|---|---|---|
| 2018 | 23 / 2 | Baskin directory memento 2018-12-13 (department_page_same_year) / 2017-18 General Catalog PDF (official_catalog: Takayama, Whittaker) |
| 2019 | 3 | Baskin directory memento 2019-09-17 (Smith, Whittaker, H. Lee) |
| 2020 | 2 | Baskin directory memento 2020-08-13 (Smith, H. Lee) |
| 2021 | 17 | Baskin directory memento 2021-04-11 |
| 2022 | 17 | Baskin faculty directory memento 2022-06-25 and the 2022-23 catalog (H. Lee: catalog only after name form "Herbie") |
| 2023 | 17 | 2023-24 catalog (verified 2023-06-23) |
| 2024 | 17 | 2023-24 catalog (academic year touches 2024, D-0197(1)) |
| 2025 | 17 | Baskin faculty directory memento 2025-05-21 (16) and the 2025-26 catalog (verified 2025-06-25) |
Each gap year's evidence item (url, sha256, verbatim quote, observed, kind, proves_years) is in census-overrides-school.json `gap_year_evidence`;
`gap_ladder` logs what closed each year. Titles are professor grades throughout (Assistant/Associate/Professor, Distinguished Chair Professor; Takayama "Acting
Associate Professor"). The Lee homonyms are separated by department (Dongwook Lee, Applied Mathematics; David T. Lee, Computational Media; Herbie Lee, Statistics).
Quotes carry no contact details (the 2022 directory prints an email between name and title, so those quotes use "[...]").

## Round 2 (per PI)
Not needed: round 1 closed every PI-year. No per-PI profile, CV or lab-page sources were used, no PI was marked searched_no_source and no period was written.

## Owner notes
- The census row of Adam M. Smith lists only 2017 and 2026, although the stored directory mementos of 2018-12, 2019-09, 2020-08 and 2021-04 name him
  ("Adam Marshall Smith" in 2018, "Dr. Adam M. Smith" later): probably a name-form miss in the listing parse (a stage 1 question, not changed here).
- Herbert K. H. Lee (a census-overrides entry with aliases already) keeps its alias fields; the new fields sit beside them.

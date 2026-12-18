# UBC stage 4: appointment periods

## SNS leftovers extra round (claude-sns2-1217, 2026-12-17, D-0191)

First ladder round for Thomas Fritz (the first-pass `deep` step is not a ladder round).
- Thomas Fritz 2022-24: OPEN, one round. He is listed as Affiliate Professor in 2019-2021 and Affiliate Associate Professor from 2025. All 21 Wayback captures of cs.ubc.ca/people/faculty in 2022-2024 were read (6 fetched this round); each has the affiliate section and none names him. His own profile has no capture in 2022-2024, and a web search found no dated UBC page naming him then (2022-23 conference profiles give the University of Zurich). A lapse of the affiliate appointment is plausible but not provable; not markable with one round. A second round (UBC news, Faculty of Science pages, UZH page dated 2022-24) would allow marking.
- The other open ubc items ("no period, listing years []") belong to the add-periods worker and were not touched.
- Gate 4: Thomas Fritz stays open (2022-2024).

## Periods for PIs with no listing year, round 3 (D-0195, 2026-12-17)
Gate 4 open "no period, listing years []": 23 -> 7 (Thomas Fritz's UNRESOLVED gap years are a different item and untouched). 16 PIs now have a reviewed period (`s4_addperiods_20261217`), all `explicit_appointment_statement`:
- 15 from the PI's own ORCID employment row in the stored copy in schools/ubc/raw/school-captures.sqlite (nothing fetched), naming UBC or UBC Okanagan, a faculty rank (D-0196) and a start year. Start years: 2006 Najjaran; 2014 Foulds; 2015 Chen Feng, Zheng Liu; 2017 Gene Moo Lee; 2018 Chaaban, Cao, Abdelaziz; 2020 Ortner; 2021 Greyson, Ronquillo, Hacihaliloglu, Zou; 2022 Abdulai; 2025 Lingyu Wang. Earliest qualifying UBC row used (Chen Feng, Zheng Liu, Foulds, Lee, Hacihaliloglu start on an Assistant or Associate row).
- Liwei Wang: his official UBC Okanagan engineering profile says he joined in July 2014 as Assistant Professor (start 2014).
Ends dated on the same record (D-0148): Najjaran 2021 (moved to Victoria 2022), Zou 2024 (moved to Columbia 2024-08).

Open (7), each with `why_no_period`: Woonghee Tim Huh, Christoph Hauert, J Mark Ansermino (stored ORCID public-record copy is a biography only, no employment rows); Michael Jeffrey Ward, Roger Tam, Peter Black (own or clinic page gives the current title with no appointment year); H.F. Machiel Van der Loos (retirement notice, emeritus, no appointment year, D-0197).

## Research round for the six open no-period PIs (D-0189, D-0195, D-0199; 2026-12-17)
Gate 4 open "no period, listing years []": 6 PIs closed here; Thomas Fritz and H.F. Machiel Van der Loos untouched (other workers).
Reviewed `s4res_periods_20261217`; no D-0199 (rung 3) period was needed at UBC.
- Rung 1, own stored ORCID employment rows (D-0195; read from the `affiliationGroups.json` copies in schools/ubc/raw/school-captures.sqlite, ORCID not contacted). Round 3 had looked only at the bio copy (`public-record.json`) and missed that the rows exist: Woonghee Tim Huh, Professor, UBC Sauder School of Business, start 2009-07 (period 2009); Christoph Hauert, Professor, UBC Mathematics, 2008-07 (2008); J Mark Ansermino, Professor, UBC Anesthesiology, Pharmacology & Therapeutics, 2001-08 (2001). Each evidence item carries the row's `json_pointer` and the verbatim `"startDate":{...}` slice in `quotes`.
- Rung 2, earliest dated archived copy of the PI's own or official page (Wayback through the kit; CDX history tried for each page): Michael Jeffrey Ward 2002 (www.math.ubc.ca/~ward/, memento 2002-09-30, "Position: Professor", "last modified September 20, 2002"; the personal.math.ubc.ca address is archived only from 2022); Roger Tam 2021 (blogs.ubc.ca/rogertam, memento 2021-01-16, Associate Professor in the UBC Department of Radiology and School of Biomedical Engineering; no earlier copy of the page); Peter Black 2016 (Vancouver Prostate Centre profile, memento 2016-07-03, Associate Professor, Department of Urologic Sciences, UBC; Professor in the 2018-02 copy). All three are lower bounds.
- Gate 4: ubc open 8 -> 2 (Thomas Fritz gap 2022-24 and Van der Loos, both outside this task).

## 2026-12-18 residue round 2 (UBC-S4RES2-1218, D-0187)
Gate 4 open 2 -> 0.
- H.F. Machiel Van der Loos: period 2010-2023 (reviewed `s4res2_periods_20261218`). Start 2010 is a lower bound: the earliest archived copy of his official UBC Mechanical Engineering profile (2010-08-25) names him Associate Professor; Wayback prefix CDX 1996-2026 shows no earlier copy. End: the 2023-02-09 copy still says Associate Professor and announces his retirement in 2023; the 2024-01-18 copy says Associate Professor Emeritus (D-0148, D-0197(4)). The retirement month is not stated, so 2023 is the last possibly active year.
- Thomas Fritz 2022-2024: round 2 read his own cs.ubc.ca profile history (copies only 2021-06-15 and 2025-11-13), his ~fritz page (asset files only) and his Zurich page (2023-03-22: Associate Professor, University of Zurich, no UBC post). With round 1 (all 21 faculty-list captures of 2022-2024), marked searched_no_source under D-0191; the affiliate appointment may have lapsed, which is not provable.

# Monash: stage 4 (faculty periods and gap years)

Campaign: every school through gate 4 (owner 2026-12-17, D-0187), coordinator claude-s4-1217.

## 2026-12-18 first-pass runner output (periods_school.py), reviewed by the coordinator

The runner (fetch, extract, gaps, extend, deep) was stopped during `deep` on 2026-12-18 after it had proved one year in 33 per-PI records; the remaining holes are department-years and go to a department-first round. Gate 4 open: 65 before, 56 after.

- Gap years closed by dated captures (`gaps` step), each a bridged period with a lower-bound start, no end, and `asof` at the last dated source: Aamir Cheema 2017, Simon Colton 2019, Dragan Gasevic 2019, Nemai Chandra Karmakar 2019, Arthur J. Lowery 2019, Amrik Sohal 2021, Bonsoo Koo 2021, Ian M. Wanless 2019. Sources are Faculty of IT and ECSE staff lists, research.monash.edu person pages and the faculty person lists, all Wayback captures.
- Quotes that carried a staff email were split around it into a `quotes` list, so no contact detail is committed (Cheema, Colton, Gasevic, Sohal, Koo).
- `faculty-periods.json`: Frada Burstein 1992 ("has been working with the Faculty of Information Technology at Monash University since 1992", research.monash.edu captures 2019 and 2026).
- `gap-year-evidence.json` and `department-gap-years.json` record the pages tried per PI and per department-year.
- Open after this round: 56 PIs, holes mostly in 2018, 2020 and 2021 between Faculty of IT listings.

## Source ladder (D-0143, 2026-12-18, task MONASH-S4RES-1218): department-first round

Gate 4 open: 56 before, 17 after (39 PIs fully closed, 17 left with partial proof under D-0149; `gate4_wt.py monash`). Every cited capture is stored by the kit (school-captures.sqlite or listings/raw/captures.sqlite) and was re-checked: sha256 present, each quoted piece present in the capture text, capture year equals `proves_years`. Quotes carry the name and the title only; staff e-mail lines on the ECSE and EBS pages were left out. Closures are recorded as `gap_year_evidence` on each PI (no new periods, so no open year is hidden).

Method. The 56 holes were one problem: the FIT "Find a researcher" page shows a different 48-card sample on every capture, and the 2018/2020/2021 roster captures that exist are samples, so no listing names most PIs in those years. The round therefore read, per department-year, every other dated department page of that year (D-0187 order: department level before person level):

| Source (all dated captures, observed = memento date) | Years closed (PI-years) |
|---|---|
| ECSE academic staff pages (ecse-people, 2020-05-04 to 2023-03-08; ECSE home 2024-02 and 2025-01 for A/Professor Yan Wong) | 2020: 7, 2021: 6, 2022: 3, 2023: 3, 2024: 1, 2025: 1 |
| FIT "Our people" (2018-04-02, 2018-10-03, 2020-04-07, 2020-11-03, 2021-04-14: deans, associate deans, heads of department with ranks) | 2018: 7, 2020: 10, 2021: 2 |
| FIT HCC people page (2020-07-18, 2021-06-21, 2022-05-20) | 2020: 8, 2021: 1, 2022: 2 |
| FIT "Find a researcher" copies already stored (2020-08-01, 2020-11-27, 2021-01-15, 2021-10-24, 2022-01-22, 2022-06-29) | 2020: 4, 2021: 3, 2022: 2 |
| FIT A-Z research staff list, URL variant ?sid=171&pid=2585 (2018-10-14, footer "Last updated: Sep 2018"): the same roster slot that lists these PIs in 2017 and 2019 | 2018: 6 |
| FIT DSAI group people pages (AI, ML, optimisation 2020-08-23; optimisation 2021-10-23) | 2020: 4, 2021: 2 |
| FIT SSC group people pages (software engineering 2020-08-13 and 2021-07-29, OVIS 2021-05-15, cybersecurity 2022-08-09) | 2020: 1, 2021: 2, 2022: 1 |
| EBS staff directory (Monash Business School, 2020-08-14) | 2020: 4 |
| research.monash.edu profile page (Floyd Mueller, titled Professor, 2023-06, 2024-04, 2025-04) | 2023: 1, 2024: 1, 2025: 1 |
| FIT COSI centre people page (2020-04-06) | 2020: 1 |

Ladder steps. Step 1 (same roster, other copies): FIT find-a-researcher both URL eras, the embed and `?v=` copies, A-Z research staff and its pid variants; CDX for 2018 is empty for both find-a-researcher eras, the A-Z list has one 2018 copy (used). Step 2 (other department pages): the FIT people, group and centre pages above, found by a prefix inventory of www.monash.edu/it/our-research, /it/research, /it/dsai, /it/hcc, /it/ssc, and the EBS and ECSE prefixes. Step 3 (dated catalogs): Monash handbook unit pages name unit coordinators without ranks, so they were not used; no dated FIT annual or research report was found in the stores. Step 4 (archived JSON): none exists for these pages. Step 5 (per-PI pages) was done by `deep`; only the Floyd Mueller profile pages were added.

Judgement calls (see owner decisions in the report). "Dr" only: the FIT find-a-researcher page prints "Dr" with no rank (Julian Garcia Gallego 2021); it is the roster slot that counted his other years, so it was accepted. Judy Sheard (2018 Our people, "Associate Professor Judy Sheard") is read as Judithe Sheard. Not used: the ECSE "Researcher spotlight" for Faezeh Marzbanrad 2024 and 2025 ("Dr", no rank, not a staff list). Yan Tat Wong and Yan Wong are two census names for one person and share the evidence.

### Still UNRESOLVED (17 PIs, gate 4 lists them; each has `unproven_years`, `why_unproven` and a per-year `gap_ladder`)
- ECSE 2024 and 2025 (Dana Kulic, Emanuele Viterbo, Mehrtash Harandi, Yi Hong, Mehmet Rasit Yuce, Bill Corcoran, James Saunderson, Rajendran Parthiban, Faezeh Marzbanrad): the ECSE academic staff page has captures 2017-2023 and 2026 only; the 2025-03-09 `about-us/our-people` landing page names no academic staff.
- EBS 2023 (Dianne Cook, Athanasios A. Pantelous, Rob J. Hyndman, Klaus Ackermann): the EBS staff directory has no 2023 capture; the research.monash.edu EBS persons list has none for 2023.
- 2020: Vincent Lee, Misita Anwar, Xin Ma (no 2020 page names them; the 2020 roster captures are half samples). 2021: Reza Haffari (the DSAI machine-learning people page has no 2021 capture).
- No year closed by D-0191 (`searched_no_source`): this is round 1 for these PI-years.

### Coordinator review (2026-12-18)

All 84 new gap-year items were re-checked against the stored captures (quote pieces joined by " | " are each verbatim). Accepted: Julian Garcia Gallego 2021 from a "Dr" card on the same find-a-researcher roster that gave his other years (D-0203). Note for stage 3: "Yan Tat Wong" and "Yan Wong" are two census names for one ECSE Senior Lecturer and share evidence here; a PI merge is a stage-3 decision.

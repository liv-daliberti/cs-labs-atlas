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

## Source ladder round 2 (D-0143, D-0191, 2026-12-18, task MONASH-S4RES2-1218)

Gate 4 open: 17 before, 0 after (`gate4_wt.py monash`: 14 PIs closed with `gap_year_evidence`, 3 closed as `searched_no_source`). Every new item (23) was re-checked against the stored capture: sha256 present in school-captures.sqlite, each quoted piece (joined with " [...] ") present in the capture text, capture year equal to `proves_years`, observed equal to the memento date. Quotes carry the name and the title only; the portal pages print the staff address next to the name and it was left out.

Method. Round 1 had searched the unit staff lists; round 2 went to the research.monash.edu portal (person pages `/en/persons/<name>` and the ECSE persons list), one whole-window CDX per URL (cached in the school store), then read the capture in the hole year.

| Source (dated captures, observed = memento date) | PI-years closed |
|---|---|
| research.monash.edu person pages, ECSE: Kulic 2024-04-13 and 2025-03-22, Viterbo 2024-06-05 and 2025-06-13, Yi Hong 2024-04-18 and 2025-05-14, Yuce 2024-01-07 and 2025-03-05, Corcoran 2024-05-20 and 2025-04-17, Saunderson 2024-05-24 and 2025-06-22, Parthiban 2024-03-03 and 2025-06-17, Marzbanrad 2024-05-27 and 2025-06-19 | 2024: 8, 2025: 8 |
| research.monash.edu ECSE persons list (2024-06-18, 2025-06-18: "Electrical and Computer Systems Engineering - Associate Professor"); Harandi has no person-page capture under the portal slug | 2024: 1, 2025: 1 (Harandi) |
| research.monash.edu person pages, EBS 2023: Cook 2023-11-30, Pantelous 2023-09-26, Hyndman 2023-03-14, Ackermann 2023-03-06 | 2023: 4 |
| research.monash.edu person page, Haffari 2021-03-02 ("Assoc Professor", Department of Data Science & AI) | 2021: 1 |

Judgement calls. "Dr" rows count as listings (D-0203): Corcoran 2024, Saunderson 2024 and 2025, Marzbanrad 2024 and 2025, Ackermann 2023 (all print a Senior Lecturer or fellowship title and the unit on the page). Name variants: the portal prints "Mehmet Yuce" (census Mehmet Rasit Yuce), "Raj Parthiban" (census Rajendran Parthiban; slug rajendran-parthiban), "Mehrtash Tafazzoli Harandi" (census Mehrtash Harandi; the ECSE staff page of 2019-2023 links the same person), "Athanasios Pantelous", "Rob Hyndman"; each is the same person on the same unit. Marzbanrad's earlier "Researcher spotlight" is still not used; her portal person pages are.

### D-0191 marks (`searched_no_source`, rounds 2): 2020 for Vincent Lee, Misita Anwar, Xin Ma
Round 1 read every 2020 FIT, HCC, DSAI, SSC, COSI and EBS page and the find-a-researcher copies (half-sample rosters). Round 2 asked for their portal person pages over the whole window: Vincent Lee 12 captures (2019-07, 2019-10, then 2021-05 onward), Xin Ma 12 (2019-12, then 2021-02 onward), Misita Anwar 12 (2019-07 to 2019-12, then 2021-02 onward): none in 2020. The portal unit lists have no 2020 capture for the FIT and EBS persons pages (round 1 CDX), and no 2020 news or event page naming them with a title is stored. No dated catalog or report is stored. Each `gap_ladder` 2020 entry logs both rounds; the three years are listed in `searched_no_source` (rounds 2, D-0191). Papers of those years are not admitted.

### Not reachable
Monash handbook and engineering/business annual reports (round 1 and 2): none stored or found for the hole years.

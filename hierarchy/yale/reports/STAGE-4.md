# yale: Stage 4 (appointment periods)

Owner takeover 2026-12-18 (D-0187, 'take over any stage 4 work ... get to 105'), coordinator claude-s4-1217.

## Source ladder, prep round (D-0143, claude-s4-1217 prep, 2026-12-18)

Gate 4 on a copy of main (base commit in BASE.txt): before `{"school": "yale", "gate": "fail", "open": 19, "counts": {"contiguous_listings": 127}}`; after `{"school": "yale", "gate": "fail", "open": 4, "counts": {"contiguous_listings": 142, "gap_unresolved": 4}}`. Closures are in the copy only (census-overrides-school.json `gap_year_evidence`, D-0149); the coordinator merges per PI.

### Sources used (each cited sha256 is in the school capture store)

| capture (memento) | page | kind | PIs and years proven |
|---|---|---|---|
| 20170505093516 | http://seas.yale.edu:80/faculty-research/faculty-directory? | department_roster_other_copy | Aaron M. Dollar: 2017; James S. Duncan: 2017; Richard E. Carson: 2017 |
| 20180108090919 | http://seas.yale.edu:80/faculty-research/faculty-directory? | department_roster_other_copy | Aaron M. Dollar: 2018; James S. Duncan: 2018; Richard E. Carson: 2018 |
| 20200515032410 | http://catalog.yale.edu/ycps/subjects-of-instruction/computer-science/ | official_catalog | Dirk Bergemann: 2020; Ronald Coifman: 2020; Mark Gerstein: 2020; John Lafferty: 2020; Rajit Manohar: 2020; Leandros Tassiulas: 2020; Julian Jara-Ettinger: 2020; Smita Krishnaswamy: 2020 |
| 20200911131426 | https://seas.yale.edu/faculty-research/faculty-directory | department_roster_other_copy | James S. Duncan: 2020; Richard E. Carson: 2020 |
| 20200927043310 | https://statistics.yale.edu/people/faculty | department_roster_other_copy | Sekhar Tatikonda: 2020; Yihong Wu: 2020; L. Elisa Celis: 2020; Andrew R. Barron: 2020 |
| 20201101004115 | http://catalog.yale.edu/ycps/subjects-of-instruction/computer-science/ | official_catalog | Aaron M. Dollar: 2020 |
| 20210126025000 | https://seas.yale.edu/faculty-research/faculty-directory | department_roster_other_copy | James S. Duncan: 2021; Richard E. Carson: 2021 |
| 20210302050900 | https://cpsc.yale.edu/people/secondarily-appointed-faculty | department_page_same_year | Dirk Bergemann: 2021; Ronald Coifman: 2021; Mark Gerstein: 2021; John Lafferty: 2021; Rajit Manohar: 2021; Leandros Tassiulas: 2021; Julian Jara-Ettinger: 2021; Smita Krishnaswamy: 2021; Aaron M. Dollar: 2021 |
| 20210303062001 | https://statistics.yale.edu/people/faculty | department_roster_other_copy | Sekhar Tatikonda: 2021; Yihong Wu: 2021; L. Elisa Celis: 2021; Andrew R. Barron: 2021 |
| 20220518195259 | https://cpsc.yale.edu/people/secondarily-appointed-faculty | department_page_same_year | Dirk Bergemann: 2022; Ronald Coifman: 2022; Mark Gerstein: 2022; John Lafferty: 2022; Rajit Manohar: 2022; Leandros Tassiulas: 2022; Julian Jara-Ettinger: 2022 |
| 20230128034812 | https://seas.yale.edu/faculty-research/faculty-directory | department_roster_other_copy | James S. Duncan: 2023 |
| 20230206025959 | https://cpsc.yale.edu/people/secondarily-appointed-faculty | department_page_same_year | Dirk Bergemann: 2023; Ronald Coifman: 2023; Mark Gerstein: 2023; John Lafferty: 2023; Rajit Manohar: 2023; Leandros Tassiulas: 2023; Julian Jara-Ettinger: 2023 |
| 20230602125325 | https://statistics.yale.edu/people/faculty | department_roster_other_copy | Anna Gilbert: 2023; Sekhar Tatikonda: 2023; Yihong Wu: 2023; Andrew R. Barron: 2023 |
| 20240414070314 | https://seas.yale.edu/faculty-research/faculty-directory | department_roster_other_copy | James S. Duncan: 2024 |
| 20240414210557 | https://statistics.yale.edu/people/faculty | department_roster_other_copy | Anna Gilbert: 2024; Sekhar Tatikonda: 2024; Yihong Wu: 2024; Andrew R. Barron: 2024 |
| 20240418233312 | https://cpsc.yale.edu/people/secondarily-appointed-faculty | department_page_same_year | Dirk Bergemann: 2024; Ronald Coifman: 2024; Mark Gerstein: 2024; John Lafferty: 2024; Rajit Manohar: 2024; Leandros Tassiulas: 2024; Julian Jara-Ettinger: 2024 |
| 20250117141718 | https://seas.yale.edu/faculty-research/faculty-directory | department_roster_other_copy | James S. Duncan: 2025 |
| 20250121061027 | https://statistics.yale.edu/people/faculty | department_roster_other_copy | Anna Gilbert: 2025; Sekhar Tatikonda: 2025; Yihong Wu: 2025; Andrew R. Barron: 2025 |
| 20250325200357 | https://cpsc.yale.edu/people/secondarily-appointed-faculty | department_page_same_year | Ronald Coifman: 2025; John Lafferty: 2025; Rajit Manohar: 2025; Leandros Tassiulas: 2025; Julian Jara-Ettinger: 2025 |

### Per PI

- Dirk Bergemann: gap years [2020, 2021, 2022, 2023, 2024]; closed ['2020', '2021', '2022', '2023', '2024']; still open []
- Ronald Coifman: gap years [2020, 2021, 2022, 2023, 2024, 2025]; closed ['2020', '2021', '2022', '2023', '2024', '2025']; still open []
- Mark Gerstein: gap years [2020, 2021, 2022, 2023, 2024]; closed ['2020', '2021', '2022', '2023', '2024']; still open []
- John Lafferty: gap years [2020, 2021, 2022, 2023, 2024, 2025]; closed ['2020', '2021', '2022', '2023', '2024', '2025']; still open []
- Rajit Manohar: gap years [2020, 2021, 2022, 2023, 2024, 2025]; closed ['2020', '2021', '2022', '2023', '2024', '2025']; still open []
- Leandros Tassiulas: gap years [2020, 2021, 2022, 2023, 2024, 2025]; closed ['2020', '2021', '2022', '2023', '2024', '2025']; still open []
- Julian Jara-Ettinger: gap years [2020, 2021, 2022, 2023, 2024, 2025]; closed ['2020', '2021', '2022', '2023', '2024', '2025']; still open []
- Smita Krishnaswamy: gap years [2020, 2021]; closed ['2020', '2021']; still open []
- Aaron M. Dollar: gap years [2017, 2018, 2020, 2021]; closed ['2017', '2018', '2020', '2021']; still open []
- Anna Gilbert: gap years [2023, 2024, 2025]; closed ['2023', '2024', '2025']; still open []
- Chi Liu: gap years [2017, 2018, 2019, 2020, 2021, 2023, 2024, 2025]; closed []; still open [2017, 2018, 2019, 2020, 2021, 2023, 2024, 2025]
- James S. Duncan: gap years [2017, 2018, 2020, 2021, 2023, 2024, 2025]; closed ['2017', '2018', '2020', '2021', '2023', '2024', '2025']; still open []
- Richard E. Carson: gap years [2017, 2018, 2020, 2021]; closed ['2017', '2018', '2020', '2021']; still open []
- Sekhar Tatikonda: gap years [2020, 2021, 2023, 2024, 2025]; closed ['2020', '2021', '2023', '2024', '2025']; still open []
- Van H. Vu: gap years [2017, 2018, 2020, 2021]; closed []; still open [2017, 2018, 2020, 2021]
- Yihong Wu: gap years [2020, 2021, 2023, 2024, 2025]; closed ['2020', '2021', '2023', '2024', '2025']; still open []
- L. Elisa Celis: gap years [2020, 2021]; closed ['2020', '2021']; still open []
- Edward H. Kaplan: gap years [2017, 2018, 2019, 2020, 2021]; closed []; still open [2017, 2018, 2019, 2020, 2021]
- Andrew R. Barron: gap years [2017, 2018, 2020, 2021, 2023, 2024, 2025]; closed ['2020', '2021', '2023', '2024', '2025']; still open [2017, 2018]

### D-0191 marks

None. No PI-year has two logged rounds; the open years below got one round and stay UNRESOLVED.

### Still open after this prep round (4 PIs; one round each, not D-0191)

- Edward H. Kaplan (2017-2021) and Chi Liu (2017-2021, 2023-2025): listed only on the paged SEAS directory (`?page=1`); not fetched. CDX rows already in the Yale store: `seas.yale.edu/faculty-research/faculty-directory?page=1` 2017-09-10, 2017-11-10, 2022-05-25, 2022-10-04, 2023-09-21, 2024-02-25, 2025-02-12; and engineering.yale.edu faculty-directory 2025-04-07, 2026-01-21. 2018-2021 page=1 captures are absent from CDX; try YCPS Biomedical Engineering / SOM lists and own profile pages.
- Van H. Vu (2017, 2018, 2020, 2021): in none of the fetched SDS/SEAS pages; applied.math.yale.edu/people/faculty captures not fetched (CDX in store: 2017-03-23, 2020-08-09, 2021-01-19, 2023-04-01, 2024-01-24, 2025-01-23).
- Andrew R. Barron (2017, 2018): statistics.yale.edu/people/faculty 2017-05-01 not fetched; no 2018 capture in CDX (collapsed by year); YCPS Statistics edition 2018 is the next try.

### Notes

- Wayback was the bottleneck (shared 15 s slot, 12-15 min per request in this window). Fetched 36 captures for Yale.
- Dollar 2017-2018, Duncan 2017-2018, Carson 2017-2018 rest on the school-level SEAS faculty directory (title "Professor"), the same source stage 1 used for their 2016/2019/2022 listings. Their department is EE in the census, so this is a same-roster other copy, not CS.

## Coordinator review (2026-12-19)

- All 77 evidence items re-verified against the yale stores.
- Stage-4 keys (gap_year_evidence, gap_ladder, unproven_years, why_unproven) were unioned per PI onto main's file. claude-s3-1216's home-department fields are unchanged; there was no key overlap in the 14 shared PIs.
- Gate 4 after this round: 4 open (Kaplan, Chi Liu, Van Vu, Barron), round 2 running.

# NTU stage 4 report

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 81 open PIs (12 gap-year PIs, 69 D-0080 interpolated department-years). After: 77.
Method: every stored 200 capture in schools/ntu/raw/school-captures.sqlite (290) and schools/ntu/listings/raw/captures.sqlite (11)
was searched, text and raw HTML, for each open PI's exact name (all name orders). The stores' CDX answers were listed for
2022-2023 html captures; they hold only news, admissions and programme pages for scse, no faculty directory. Wayback was not queried.

Department-years (all PIs listed in these units stay open unless named below):
- CCDS 2022 and 2023 (34 PIs): no stored faculty directory dated 2022 or 2023; no other stored unit page names them. Open.
- MAE 2022-2023 (11 PIs): stored 2022 copy shows administrative staff only, 2023 copy the Chair's Office only. Open.
- SPMS 2023 (Mathematical Sciences): stored Math copies are 2021, 2022, 2024; Physics 2023-12-09 is stored. Open except below.
- MSE 2022 (14 PIs): stored MSE copies 2021, 2023, 2024. Open except below.
- NBS Georgios Christopoulos 2023 and S Viswanathan 2017-2021, Chan Syin 2020-23, Shen Zhiqi 2018: nothing stored. Open.

Closed years (census-overrides `gap_year_evidence`, D-0149; each sha256 is in school-captures.sqlite):
- GU Mile 2023: SPMS Physics faculty list captured 2023-12-09, "GU Mile Associate Professor".
- TONG Ping 2023: ASE staff directory captured 2023-12-11, "Associate Professor, School of Physical & Mathematical Sciences / Courtesy Appointment".
- Zheng LIU 2022 and Teo Hang Tong Edwin 2022: EEE faculty list captured 2022-06-29, "Associate Professor, School of Materials Science & Engineering (Joint Appointment)".
- Lau Chiew Tong 2021 (partial; 2020, 2022, 2023 still open): dr.ntu.edu.sg profile captured 2021-05-10, "Associate Professor, School of Computer Science and Engineering".
These four fully closed PIs use gap_year_evidence instead of a one-year period (the user's D-0149 instruction).

Gate 4 after: 77 open (run with main's gate tools, which read gap_year_evidence).

## Wayback round (D-0151, 2026-12-11)
Prefix CDX queries 2022-2023 (one per host/era, collapse by URL): ntu.edu.sg/computing (0 captures), /scse/about-us (2: no faculty directory),
/mae/about-us (11: faculty page is the stored 2022 admin-staff view; no 2023 faculty list), /mse/about-us (24: no 2022 faculty list;
four 2022-01 per-person pages, none an open PI), /spms/about-us (149: Mathematical Sciences faculty only 2022, none for 2023).
Result: Wayback holds no CCDS/SCSE, MAE, MSE-2022 or SPMS-Mathematics-2023 faculty directory.
D-0151 route instead: dated SCSE school news items naming professors with titles (11 fetched of 34 queued, one fetch at a time).
Closed (gap_year_evidence, kind news_item, news publication date as observed):
- 2023: 14 PIs from "31 SCSE faculty listed in Stanford University's Top 2% Scientists' Study (2022)", published 05 Jan 2023 (Guan, Rajapakse, Li Mo, Zhang Jie, Lee Bu Sung, Kong, Luo, Qian, Zhang Hanwang, Lu, Lin Guosheng, Zhao Jun, Liu Ziwei, Wen Yonggang); Miao Chunyan 2023 (IEEE Fellow item, 05 Jan 2023); Bhowmick 2023 (22 Aug 2023).
- 2022: Zhang Jie (Professor Installation Ceremony item, 12 Oct 2022), Wen Yonggang (13 May 2022), Bhowmick (04 May 2022 and 30 Sep 2022).
Fully closed by this round: Zhang Jie, Wen Yonggang, Bhowmick. The others in the Stanford list still need a 2022 source.
Not fetched (23 queued news pages, ~7 min each): see scratch-ntu/fetchlist.json in the worktree. Not tried: per-PI gaps Chan Syin, Shen Zhiqi 2018, Christopoulos 2023, S Viswanathan 2017-2021.

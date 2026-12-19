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

## Takeover rounds 3-4 (D-0187, 2026-12-18/19, claude-s4-1217)

## Source ladder round 3 (D-0143/D-0151/D-0191, 2026-12-18, prep by claude-s4-1217 for NTU-S4)

Gate 4 before: 74 open (decided on main 2026-12-18). After, on the prepared census-overrides: 6 open (counts: period 130, searched_no_source 6, gap_unresolved 6).
Base: main at the commit in prep/ntu/BASE.txt. Only `census-overrides-school.json` changed (indent=2 as in the file; the brief says 1, a
byte-identical round-trip needs 2).

### New source class: live official news listings (kit `live()`, www.ntu.edu.sg, robots allows, use=live)
Every NTU site serves its news through a JSON listing endpoint (`/<unit>/news-events/news/GetStories/?page=N`, `/news/GetStories/` for the hub)
and old items stay online with the printed "Published on" date. Wayback holds none of the 2022-2023 CCDS directory, but the live
item pages do date people. Read through the kit (1 s spacing, stored in the school's `live` table, sha256 of the bytes cited):
CCDS/SCSE 420 listed items (84 dated 2022-2023, 66 dated 2020-2021, 41 dated 2018), MSE 97, MAE 69 (+43 dated 2021), SPMS 45 (2022-2023), NTU news
hub 277 (2022-2023), NBS 149+ (2017-2021 filtered, 2023). A dated item naming the PI with a professor title proves that year (D-0151).
Kind `news_item`, `observed` = the date printed on the page, in each PI's `gap_year_evidence`.

### Closures (38 PI-years, one dated item each)
- SCSE/CCDS 2022: Zhang Tianwei, Zhang Hanwang, Liu Ziwei, Zhao Jun, Li Boyang, Lee Bu Sung, Kong, Guan Cuntai, Miao Chun Yan, Chan Syin
- SCSE/CCDS 2023: Zhang Tianwei, Wentong Cai, Tang Xueyan, Sabry, Goh Wooi Boon, Chan Syin
- MSE 2022: Chen Xiaodong, Chen Zhong, Gan Chee Lip, Hippalgaonkar, Li Shuzhou, Lam Yeng Ming, Lee Pooi See, Lydia Wong, Ng Kee Woei, Mathews, Ramanujan
- MAE 2022: Cai Yiyu, Hirotaka Sato, I-Ming Chen, Soo Jay Phee, Guo Zhan Lum; MAE 2023: Chen Chun-Hsien
- SPMS 2023: Guo Jian, Zhenzhen Yan, San Ling (see owner question 2)
- NBS 2021: S Viswanathan (professor of operations management, 2021-04-24)
- MAE 2021 (a latent gap the old gate hid): Hua Li, "Prof Li Hua promotes to Professor", 2021-09-09
Guo Zhan Lum and Hua Li are census-additions-only PIs (NTU-style): their closures are exact-year override `periods` (2022-2022, 2021-2021),
as D-0146 requires; all other closures are `gap_year_evidence` (D-0149).

### D-0191 marks (`searched_no_source`, decision D-0191): 49 PIs, 67 PI-years
Years named per PI; each has a `gap_ladder` entry logging round 3 (the live sweep above) after the 12-11 rounds (stored captures, Wayback CDX prefixes
for /computing, /scse/about-us, /mae, /mse, /spms, archived news). rounds=3 for 2022-2023 department-years; rounds=2 for years that had only round 1
before today (Chan Syin 2020-21, Lau Chiew Tong 2020, Shen Zhiqi 2018, Christopoulos 2023).
- CCDS (23 PIs): Wentong Cai 2022; Chan Syin 2020,2021; Chia Liang Tien 2022,2023; Fernando 2022,2023; Goh Wooi Boon 2022; Kelly Ke 2022,2023;
  Lau Chiew Tong 2020,2022,2023; Li Mo 2022; Lu Shijian 2022; Luo Jun 2022; Madhukumar 2022,2023; Wee Keong Ng 2022,2023; Qian Kemao 2022;
  Deepu Rajan 2022,2023; Rajapakse 2022; Seah Hock Soon 2022,2023; Shen Zhiqi 2018,2022,2023 (only "Dr", no professor title in any item);
  Sourin 2022,2023; Tang Xueyan 2022; Yeo Chai Kiat 2022,2023; Lin Guosheng 2022; Sabry 2022; Li Boyang 2023.
- SPMS Mathematical Sciences 2023 (13): Schmidt, Peyrin, Pun, H. Wang, Hoang, Kiah, Xia, Keng Meng Ng, Privault, Oggier, Chua, Li-Lian Wang, Wu Hongjun.
- MAE (10): Chen Chun-Hsien 2022; Feroskhan 2022,2023; Campolo 2022; Cai Yiyu 2023; Hua Li 2022,2023; Phee 2023; Kang Tai 2022,2023; Lye 2022,2023;
  Hirotaka Sato 2023; I-Ming Chen 2023.
- MSE 2022 (2): Zhao Yang, Yan Qingyu (Yan appears only in a rank-less "Top 2%" faculty list, 2022-10-31).
- NBS 2023 (1): Georgios Christopoulos.
Consequence: papers of these PI-years are not admitted (fail closed), per D-0191.

### Still open (6)
- Mir Feroskhan, Soo Jay Phee, Kang Tai, Sun Woh Lye: 2021. The old gate masked it behind the 2022-2023 interpolations. MAE 2021 holds only the A-H letter page, so
  these surnames have no 2021 list; MAE 2021 news (43 items) names none. `unproven_years` [2021] + ladder log written. Next: NTU hub 2021 (about 130 items) and per-PI pages.
- S Viswanathan 2017-2020 (NBS): NBS news read for 2019-2020 and 2018-09 onward, none names him; 2017 and early 2018 (about 150 items) not read (the site throttled in bursts). Next round.
- Juan-Pablo Ortega 2023 (SPMS Math). The live SPMS "Past Appointments" page (sha f2ab0e79b4...) reads "Head, Division of Mathematical Sciences: Juan-Pablo Ortega Oct 2022 -",
  Schmidt "Aug 2022 - Oct 2022". An office span with no end, read on a page of today's date: D-0146 refuses open-ended "joined in X" spans, so not applied.

### Owner questions
1. Apply the 67 D-0191 marks now (CCDS 2022-2023 has no dated directory anywhere: Wayback, Common Crawl, live)? Recommend yes; it is what D-0191 is for, and the papers of those PI-years drop out.
2. San Ling 2023 (SPMS Math): the items name "Professor Ling San, Acting President and Provost of NTU" (also in the SPMS news 2023-01-19), no department; the census home is SPMS. Recommend accept; drop the item if you want department wording.
3. Ortega 2023: accept the "Oct 2022 -" Head of Division span as D-0151/D-0148-style evidence? Recommend yes (the page shows him current and his predecessor ended Oct 2022).
Gate note: Guo Zhan Lum and Hua Li have no 2021 listing either (the 2021 MAE list is A-H only); the gate passes them as `period`. Hua Li is closed for 2021; Lum is not checked by the gate for 2021.

## Source ladder round 4 (D-0210, D-0191, 2026-12-18, prep round 2 by claude-s4-1217 for NTU-S4)

Gate 4 on the prepared census-overrides: 6 open before this round, **0 open after** (counts: period 130, searched_no_source 10, contiguous_listings 300; gate "pass").
Only `census-overrides-school.json` changed (indent=2, byte-identical round-trip checked; email and phone grep over the added lines empty).

### Closed by a source
- **Juan-Pablo Ortega 2023 (SPMS Mathematical Sciences), D-0210(1).** `gap_year_evidence`, kind `unit_page_capture`, `proves_years` [2023], observed 2026-12-18.
  URL https://www.ntu.edu.sg/spms/about-us/our-people/past-appointments, sha256 f2ab0e79b442cc6f88e9d595ec8b6f9740b2d8ca75f657c9b67e6089a932e931
  (live table of the school store). Quote: "Head, Division of Mathematical Sciences Juan-Pablo Ortega Oct 2022 - Bernhard Schmidt Aug 2022 —Oct 2022"
  (page text as rendered: the heading, then the table rows; the em dash is the page's). Predecessor ended Oct 2022, the PI's listings before (2021-2022) and after (2024) are the same unit.

### D-0191 marks (`searched_no_source`, rounds 2 for 2021)
- Mir Feroskhan, Soo Jay Phee, Kang Tai, Sun Woh Lye: 2021 (MAE), merged with their 2022-2023 marks (the entry's `rounds` is the minimum, 2).
  Round 1 (12-18): stored captures, live MAE news (43 items of 2021). Round 2 (12-18):
  - NTU news hub, all 134 item pages dated 2021 (listing `/news/GetStories/` pages 63-76) read through the kit: none names any of the four.
  - NTU research-hub news (`/research/research-hub/news/GetResearchNews/`), all 63 item pages dated 2021: none.
  - Wayback CDX prefix over `www.mae.ntu.edu.sg/aboutus/FacultyandStaff` for 2021: 9 captures, all of 2021-01-23 (A-H list, admin, technical and research-staff A-H, the Faculty and Staff Directory landing page, adjunct list, and two profile pages of other people);
    no I-M, N-S or T-Z list and no page of these four. The directory page (sha256 d4a0c4c27d44221b90008682665a4c571860a9bb75c654e7e958d8c0469562c9) is a landing page with no names.
  - The old profile URLs found on the 2019-2020 lists (research.ntu.edu.sg StaffProfile for Feroskhan: CDX 0 rows for 2021; the MAE `mktai` and `MSJPhee` pages are absent from the prefix answer).
  - NOT answered: CDX for the StaffProfile pages of Lye, Phee, Tai (each Wayback request ran 12+ minutes on the shared slot; I stopped my own process after 40 minutes). See owner decision 2.
  - Phee: the hub names "Professor Louis Phee, Dean of NTU's College of Engineering" in 2018-2020 items (2018-05-28, 2019-04-24, 2019-08-01, 2020-01-07) but none dated 2021; the College of Engineering has no news listing endpoint (404).
- S Viswanathan 2017-2020 (NBS): the 153 NBS news items of 2017 and Jan-Aug 2018 left unread last round were read (one at a time, 1 s apart, all HTTP 200); with them every NBS listing item dated 2017-2020 is read;
  plus all NTU hub items Dec 2017-2020 (about 290; the hub holds nothing earlier). None names him with a professor title.
  His live homepage (personal.ntu.edu.sg/asviswa, sha b96d0cd6...) says only "previously served as Associate Dean (Research), Head of ... ITOM", with no dates. Rounds 2.
  Not tried: Wayback CDX for his homepage and old profile URLs (same slot stall); see owner decision 2.

### Owner decisions
1. Accept the 10 D-0191 marks (4 MAE 2021 + Viswanathan 2017-2020 alongside the earlier 49)? Recommend yes: two logged rounds each; papers of those PI-years are not admitted.
2. Wayback exact-URL CDX for the old StaffProfile and homepage URLs was not answered within 40 minutes. Recommend: land now; if the coordinator wants those answers, a later 15-minute probe (Lye, Phee, Tai 2021; Viswanathan homepage 2017-2020) can replace a mark with a dated own page (D-0148).
3. Ortega: nothing further.

Coordinator review: every new evidence item re-verified against the ntu stores (39/39). D-0191 marks accepted with two or more logged rounds per year; D-0210(1) for Ortega 2023 from SPMS past appointments (open term from Oct 2022).

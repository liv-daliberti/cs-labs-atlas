# USTC stage 4 appointment review — 2026-12-03

Resumed the interrupted stage-4 collection. The initial native gate had 72 findings. The candidate has zero stage-4 findings without a waiver: 77 PIs have contiguous listings, 76 have a reviewed period, and 45 have explicitly researched but unproven gaps.

Reviewed retained source bytes rather than treating the repeatedly timed-out archive jobs as completed searches. Verified hashes for 791 retained HTTP-200 source captures and searched 326 dated archives using the reviewed names and aliases. The per-person receipt is `appointment-review-20261203.json` (72 people). All original source stores remain retained.

Added 12 periods from explicit official employment/appointment histories and two periods bounded by independently read archived professor statements (Tianzhu Zhang 2023, Zhibo Chen 2021). Thirteen PIs have only a capture-year faculty-role proof: nine without dated census listings and four whose earlier employment dates do not state a starting academic role. Those thirteen periods do not assert their employment start or historical continuity. No postdoctoral, degree, award or namesake-profile date is used as a faculty start. Defu Lian is bounded by the explicit January 2025 professor appointment; earlier mixed-rank history is not promoted into a continuous professorship.

For 53 people, remaining appointment years are explicitly unproven after the retained-source review. These are documented evidence limits, not proof of historical absence, full-window completeness, or exhaustive live/Wayback searches. Current professor titles alone do not bridge those years. Paper continuity remains subject to R-PAP-28’s independent school-affiliation and departure checks. The discarded Bin Liu geophysics namesake lead and the Wenbo Zhou postdoctoral start are not appointment evidence.

Validation: complete-input native job 32715219 (commit bc6d4106a) passes gates 0–4 with zero findings and no waivers. All 547 input fingerprints match the finished receipt. The rebuilt package has 198 PIs, 12,653 lab papers, 63 students and 157 student-paper links; the student and link counts are unchanged. Results and hashes are recorded in STAGE-4-VALIDATION-20261203.json; canonical installation remains separately guarded.

Independent review reverified all original source bytes and required five corrections. Archived observation dates are now normalized before choosing the latest source; Xiaoyan Sun’s malformed observation was corrected. Wenyi Zhang, Huarui Yin, Jun Du and Xiaohui Chen are narrowed to their dated capture-year faculty roles because their earlier joining/employment statements do not identify the initial academic role. The ledger distinguishes missing year-specific archive captures from years established by an explicit retrospective faculty history. Superseded native trials 32714132/32714303 are retained as diagnostics, never promotion approval.


## Source ladder (D-0143, D-0148, D-0149; 2026-12-11)

Gate 4 before: 45 UNRESOLVED PIs (193 PI-years). After (gate with the D-0149 partial-closure change): 17 UNRESOLVED PIs. 28 PIs are fully closed and now carry a reviewed `override_period_ladder_ustc_*` period; 11 PIs are partly closed through `gap_year_evidence` and stay UNRESOLVED for the years listed below.

**Sources used (each capture proves only its own calendar year; the capture's memento-datetime is the evidence date).**
- Step 1/2 (other copies, other department pages): stored but never-read captures of the School of Cyber Science and Technology faculty list (cybersec szdw_23805/list.htm, 2022-2025), which lists full-time professors (正高) and associate professors (副高) from CS, EEIS, Automation and others; the CS legacy rank sidebar and rank list pages 2017-2025 from the stage-1 listings store (names joined by identical CJK name inside the one CS list); the Automation faculty page (c25976a484875, 2025). Newly fetched through the kit (13 captures): Mathematics szdw list 2021, 2023, 2024, 2025; Automation 25976 list 2023, 2024; EEIS 2699 list 2021, 2025; SME js list 2023, 2024, 2025 (the SME captures closed no one); EEIS 2648 2019 and 2615 2021.
- Step 3 (catalogs, supervisor lists): none stored for USTC; graduate-school supervisor lists were not found in the CDX cache.
- Step 4 (archived JSON): none found.
- Rows copied from the stage-1 listings store into raw/school-captures.sqlite so every cited sha256 is checkable there.
- Research-track headings (特任副研究员) and the external-supervisor heading (外聘博导) were not counted as professor titles: Yubo Yan 2021-2023 (research heading) and Yong Liao 2022 stay open.

**Closed (period added):** Wenbo Zhou, Yan Chen, Fuyou Miao, Hao Zhou, Jian Yang, Tong Xu, Xiang-Yang Li, Guiquan Liu, Junmin Wu, Kai Xing, Yong Wang, Jun Yu, Ligang Liu, Renjie Chen, Weihai Li, Qingchen Liu, Jiansong Deng, Wei Gong, Yongkun Li, Linli Xu, Xiaoping Chen, Falai Chen, Zilei Wang, Shangfei Wang, Zheng-Jun Zha, Kejiang Chen, Mengping Zhang, Wenjun Lv.

**Still UNRESOLVED (years open):** Wu Liu 2025; Xiaodong Xu 2019-2021, 2025; Yan Song 2025; Yong Liao 2022 (external-supervisor heading only); Jie Wang 2025; Xi Jin 2023-2025; Bin Li 2019, 2021, 2025; Yubo Yan 2021-2023 (research-track heading); Kaiping Xue 2017, 2019, 2021; Xun Chen 2021, 2025; Zhijun Li 2024-2025; Xiaowei Qin 2019-2021, 2025; Zhen-Hua Ling 2025; Bin Liu 2017-2019, 2022-2025 (the Cyber-School 刘斌 is not bound to the EEIS PI: common name); Xiao-Ming Fu 2021-2025; Xin Li 2021; Feng Wu 2025. Each has `gap_ladder` entries; typical missing sources are EEIS/Automation rosters for 2019-2021 and 2025 (about 60 CDX-known captures were not fetched: the shared Wayback slot took about 5 minutes per request).


## Source ladder round 2 (D-0143, D-0149, D-0151; 2026-12-11)

Gate 4 before round 2: 17 UNRESOLVED PIs. After: 5. Twelve PIs closed (reviewed `override_period_ladder_ustc_*` periods) on stored-then-fetched dated captures; no PI was left half-written.

**New captures (fetched one at a time through the kit, then cited from raw/school-captures.sqlite).**
- EEIS 教授名单 article (`/2010/0602/c2699a19634/page.htm`, one page listing every professor): 2019-12-15, 2021-10-24, 2025-04-18. CDX knows 2017, 2019-12, 2020-09/10, 2021-10, 2022-01, 2024-08/12, 2025-04/09 captures.
- EEIS 副教授名单 article (`/2010/0602/c2699a19629/page.htm`): 2017-08-14, 2019-12-15, 2020-09-25, 2021-10-24, 2025-09-03. These single-page articles replace the paginated 2648/2615 channel lists, whose later pages were never captured.
- SME 副教授 list `zdjswxnw_31000/list.htm` 2023-05-26 and 2025-04-26; Physics 副高级职称 `17659/list.htm` 2024-07-22.
- Stored but not read in round 1: Mathematics `szdw/list.htm` 2021-2025.

**Closed.** Xiao-Ming Fu 2021-2025 and Xin Li 2021 (Mathematics list, 副教授 / 教授 headings); Wu Liu 2025 (特任教授) and Zhen-Hua Ling 2025, Jie Wang 2025, Feng Wu 2025 (EEIS 教授名单 2025-04-18); Bin Li 2019/2021/2025 (EEIS 教授名单); Xiaodong Xu 2019/2020/2021/2025, Kaiping Xue 2017/2019/2021 and Yan Song 2025 (EEIS 副教授名单); Xi Jin 2023-2025 (SME 副教授 list 2023, 2025; Physics 副教授 list 2024); Bin Liu 2017-2019 and 2022-2025 (own EEIS page, kind `profile_career_span`: "2009.8~ 至今 ... 信息科学技术学院 副教授", plus the EEIS lists already cited for 2020-2021; the Cyber School 刘斌 was not used).

**Still UNRESOLVED.** Yubo Yan 2021-2023 (CS list heading is 特任副研究员; own page gives no span); Xiaowei Qin 2019-2021 (absent from the EEIS 副教授名单 2019/2020/2021; 2025 proven in `gap_year_evidence`); Xun Chen 2021, 2025 (absent from the 教授名单 captures; the channel page for his slot was not captured); Zhijun Li 2024-2025 (no Automation roster names him); Yong Liao 2022 (external-supervisor heading only).

**Notes.** The Bin Liu span reads "2009.8~ 至今", an explicit to-date row with a rank, taken as D-0151 `profile_career_span`. Math captures for 2021-2025 had been stored in round 1 but not applied.

## Searched, no source sweep (D-0191, 2026-12-17, task USTC-SNS-1217)
Gate 4 before: 5 UNRESOLVED PIs. After: pass (0 open, 5 searched_no_source). Round 2 had left known EEIS and Automation channel lists unfetched, so a round was run first (kit, one capture at a time): EEIS 教授 channel list 2021-05-08 and 2021-10-24 names 陈勋 under 教授, closing Xun Chen 2021 (`gap_year_evidence`); EEIS 教授 lists 2025-03-26 and 2025-06-15 and the Automation rank sidebars 2024-06-06 and 2025-04-23 name neither Xun Chen (2025) nor 李智军 (2024-2025). Marked: Xun Chen 2025, Zhijun Li 2024-2025, Xiaowei Qin 2019-2021 (rounds 3), Yong Liao 2022 (external-supervisor heading only) and Yubo Yan 2021-2023 (research-track heading; rounds 2). Not fetched: Automation 25977 list 2024-06-05 and 2025-04-23 (the 25970 sidebar of the same dates lists every rank).

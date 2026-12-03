# Chinese Academy of Sciences: stage 1 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

5 departments have roster evidence. Parsed roster observations: 7,356; distinct printed names: 1,157. These are source observations, not admitted PI counts. 30 partial/uncovered department-years remain open under the 2026-11-17 correctness gate. No historical appointment or complete year is inferred from a current roster.

| Department | Roster evidence | Partial/uncovered years still open |
| --- | --- | --- |
| ICT | yes | 2022, 2023, 2024, 2025, 2026 |
| ISCAS | yes | none |
| CASIA | yes | 2019, 2021, 2022, 2023, 2024, 2025, 2026 |
| IIE | yes | 2016, 2019, 2020, 2021, 2022, 2023, 2026 |
| UCASCS | yes | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026 |

Reviewed manifests: the existing archived roster pipeline.

All current receipts retain actual capture dates, original hashes and literal role quotes. Rendered rosters retain both the raw HTTP-200 original and settled DOM.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# CAS stage 1: NOT PASSED (2026-12-02, claude-cas-onboard-1202). Stopped after discovery, two formats and the charter eras.

Captures were not started (`run_school.sh cas` would store every ICT/IIE/UCAS capture as `unusable`: no formats yet for those eras).

Why it stopped: the shared Wayback slot (6 s per request, ~10-20 processes queued) delivered about one CDX answer per 4-6 min and one sample capture per ~10 min,
with intermittent `Connection refused`. Discovery of the 25+ URLs took ~3 h; the capture run needs ~250 slot captures plus pager pages.

## URL eras (exact-URL CDX, 2026-12-02; all in schools/cas.toml)
| dept | slot | URL | archived half-years |
|---|---|---|---|
| ICT | researchers / associate | www.ict.cas.cn/rcjy/zgjgwry/, fgjgwry/ | 2016H1-2020H2 (43 / 39 captures) |
| ICT | researchers / associate | www.ict.cas.cn/yjdw/yjy2020/, fyjy2020/ | 2020H2-2026H2 (28 / 31) |
| ISCAS | researchers / associate | www.is.cas.cn/rcdw2016/yjyzgjgcs2016/, fyjygjgcs2016/ | 2016H2-2026H1, 2022H2 missing (50 / 55) |
| ISCAS | new site | www.is.cas.cn/rcdw/yjy/, fyjy/ | 2026-08 only (1 capture each) |
| CASIA | researchers / associate | www.ia.cas.cn/rcjy/zgjgwry/, fgjgwry/ | 2016H1-2024H1 / -2023H1 (53 each) |
| CASIA | new site | www.ia.cas.cn/rcdw/yjy/, fyjy/ | 2024H2-2026 (13 / 14) |
| IIE | candidates | www.iie.cas.cn/yjdw2020/zgjkygw/, fgjkygw2020/ ; www.iie.ac.cn/jggk_101117/zzjg/kybm/dwyjs/ | 2021-2026 (15 each); 2016-2020 (20) |
| UCAS CS | professors / associate | scce.ucas.ac.cn/index.php/zh-CN/people/professors, associate-professors | 2022H2-2026 only (6 each); lecturers query refused, not answered |
Dead ends: www.ict.ac.cn/yjdw/yjy2020/ only from 2024; www.ict.ac.cn/jssgk/jssdw/ is the "about" page, not a roster; iscas.ac.cn/rcdw/yjy/ never archived; iie.cas.cn/xsjy/yjsdsjs/ no 200 capture.

## Formats (tools/listing_formats.py, tests/test_cas_listing_formats.py, commits c34368319, b7e28b73f; each checked on a real capture)
- `cas_thumbs` CASIA 2016-2024 (12 names per page, 9 pages in 2018); `cas_name_cards` CASIA 2024-2026 (20 per page, data-pagecount 7).
- `cas_ict_table` ICT 2016-2020 (25 per page, 3 pages); `cas_ict_avatars` ICT 2020-2026 (24 per page, 4 pages).
- `cas_text_names` ISCAS 2016-2026 (78 researchers in 2018, free-text names).
- TRS pager (`共N页` or data-pagecount, index_N.html) added to is_paged / page_links.
- ISCAS new site: is.cas.cn/rcdw/yjy/ 2026-08-05 is a 318-byte JS redirect stub to a dated article, so the new-site slots were removed and 2026H2 is recorded as an open gap.

## Capture chain (2026-12-02, resumable, shared queue)
Jobs 32694496 -> 32694497 -> ... -> 32694503 (8 x 59 min, `--dependency=afterany`), script scratch/onboard-1202/cas-captures.sbatch (`run_school.sh cas 8`). IIE and UCAS CS slots have no format yet: their captures will be stored `unusable` (replan with `listings/scripts/replan.py cas <slot>` after the formats).

## Session 2 (2026-12-02, claude-cas-onboard-1202): formats for every era, IIE and UCAS findings, chain 2

New formats (tools/listing_formats.py, tests/test_cas_listing_formats.py, each from a stored capture):
- `cas_td_names` (ISCAS 2023-24: Excel-pasted table, one name per td) and `cas_sourcedb_cards` (CASIA 2016: photo-and-name table); slots use the combined era formats `cas_iscas_names` and `cas_casia_old`. ISCAS 8 unusable rows now parse (39 ok, 5 nocapture).
- `cas_ucas_joomla` (UCAS CS Joomla `ul.b-listphoto`; name + 'Post:' title). The 2024-02 professors page lists 7 people on one page (no pager).
- The remaining unusable rows of ICT and CASIA (23 + 13) are all pager completeness: the plan found the first page but other pages (index_N.html) have no capture in the same half-year. Left as open gaps (no waivers).

IIE finding (stored bytes, 2026-12-02): no roster is published as static HTML in any archived era.
- 2021-2026 www.iie.cas.cn/yjdw2020/zgjkygw/ and fgjkygw2020/: `<ul id="content">` holds only a comment, 共1页 (captures 2021-06, 2023-01, 2024-06, 2026-01).
- 2016-2020: 研究队伍 redirects to yjdw_101158/brjh/; www.iie.cas.cn/yjdw_101158/yjy/ and fyjy/ hold only the table header 姓名/性别/专业技术职务/工作部门 with no rows (2018-06). The charter's old dwyjs URL is a 208-byte redirect to a research-room description (第五研究室), not a roster.
- IIE department-years therefore stay open (listing_gaps recorded in the charter). Slots point at the four real list pages so the capture evidence is stored.

## IIE alternative source search (coordinator-approved 2026-12-02)
- (a) sourcedb.iie.cas.cn: dead domain (archived response 403 "无此域名", 2019-05). No list.
- (b) Archived iie.cas.cn graduate-education pages: FOUND names. Supervisor lists with rank, kind (博导/硕导) and research room:
  - 2021-2026 `www.iie.cas.cn/xsjy2020/dsjs2020/` (招生导师列表 article, 202 names in the 2024-06 capture): format `cas_iie_supervisors`.
  - 2017-2020 `www.iie.cas.cn/yjsjy_101173/dsyd/201707/t20170712_4832169.html` (导师列表 table, 217 names with 研究员/正高级工程师/教授 in the 2018-03 capture; the channel dsyd/ is a meta-refresh to this article): format `cas_iie_supervisor_table`.
  - 2016H1-2017H1: no supervisor list found. These are supervisors, not a full staff roster (non-supervising staff are absent): owner/coordinator should judge whether they count as the department roster.
- (c) UCAS supervisor directory not searched (no dated archived list known). Older UCAS Joomla URL eras: not searched (no candidate URL).
- The IIE research-staff list pages (yjdw*) stay unusable in the plan ("no listing in the capture").

IIE roster decision: D-0108 accepts both supervisor lists as IIE's stage-1 roster, with the disclosed limit that they cover supervisors only, not non-supervising staff; IIE `title_match` now includes 博导/硕导/博士生导师/硕士生导师.

## Capture chains (all resumable, shared Wayback slot, ~6 min per CDX answer)
- chain 2: 32701857 .. 32701862 (all of cas; link 1 done, link 2 finished CASIA, link 3 (32701859) running at 20:10)
- chain 3 (IIE and UCAS CS only, scratch/onboard-1202/cas-iie-ucas.sbatch, plan_fetch with slot filters): 32703336 .. 32703339 (afterany), extended with 4 more links (see chain4: 32703557,32703558,32703559,32703560). 7 plan lines in the first 30 min, so IIE+UCAS need more links than submitted.

## Still to do
1. When the chains end: `listings/scripts/plan_fetch.py cas --check`; submit more links (chain 3 script) while unplanned rows remain.
2. `tools/listing_rows.py cas` from this worktree, then `bin/atlas stage-gate cas 1`; add `listing_gaps` years for every department-year the gate lists as open (ICT/CASIA pager gaps, ISCAS 2022H2/2026H2, CASIA associate 2023H2-2024H1, UCAS CS 2016-2022H1 and lecturers, IIE 2016H1-2017H1 and non-supervisor staff).
3. Update this report with the gate output.


## 2026-12-03 continuation: stages 0 and 1 PASS

Completed the capture-to-rows parse from the existing capture store; both current gates pass with zero blocking items. No census, PI count, papers, student coverage or release is inferred from these roster rows.

Stage 0: 11 consistent hosts, 18,136 snapshot works. Stage 1: 5 departments with roster evidence; 30 partial/uncovered department-years remain open under the 2026-11-17 correctness gate.

Planner completion check exit 0:
```
cas unplanned slot-halves: 0 []
```

| Department | Roster source | Partial or uncovered years (still open) |
| --- | --- | --- |
| ICT | True | 2022: ICT researchers and associate researchers missing ICT associate researchers; 2023: ICT researchers and associate researchers missing ICT researchers, ICT associate researchers; 2024: ICT researchers and associate researchers missing ICT associate researchers; 2025: ICT researchers and associate researchers missing ICT associate researchers; 2026: ICT researchers and associate researchers missing ICT associate researchers |
| ISCAS | True |  |
| CASIA | True | 2019: CASIA researchers and associate researchers (2016-2024H1) missing CASIA associate researchers 2016-2023; 2021: CASIA researchers and associate researchers (2016-2024H1) missing CASIA researchers 2016-2024, CASIA associate researchers 2016-2023; 2022: CASIA researchers and associate researchers (2016-2024H1) missing CASIA researchers 2016-2024, CASIA associate researchers 2016-2023; 2023: CASIA researchers and associate researchers (2016-2024H1) missing CASIA researchers 2016-2024, CASIA associate researchers 2016-2023; 2024: CASIA researchers and associate researchers (2016-2024H1) missing CASIA researchers 2016-2024, CASIA associate researchers 2016-2023; CASIA researchers and associate researchers missing CASIA researchers, CASIA associate researchers; 2025: CASIA researchers and associate researchers missing CASIA associate researchers; 2026: CASIA researchers and associate researchers missing CASIA researchers, CASIA associate researchers |
| IIE | True | 2016: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: no listing in the capture (28 text blocks, 0 title lines, no input PI name); 2019: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: no listing in the capture (28 text blocks, 0 title lines, no input PI name); 2020: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: no listing in the capture (27 text blocks, 0 title lines, no input PI name); unusable: no listing in the capture (28 text blocks, 0 title lines, no input PI name); 2021: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: listing format cas_iie_supervisors parses 0 person entries (< 5); unusable: no listing in the capture (75 text blocks, 0 title lines, no input PI name); unusable: no listing in the capture (76 text blocks, 0 title lines, no input PI name); 2022: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: listing format cas_iie_supervisors parses 0 person entries (< 5); unusable: no listing in the capture (76 text blocks, 0 title lines, no input PI name); 2023: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: listing format cas_iie_supervisors parses 0 person entries (< 5); unusable: no listing in the capture (76 text blocks, 0 title lines, no input PI name); 2026: nocapture: no archived 200 capture of the listing URL(s) in this half-year; unusable: no listing in the capture (74 text blocks, 0 title lines, no input PI name) |
| UCASCS | True | 2016: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2017: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2018: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2019: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2020: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2021: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers; 2022: UCAS CS professors, associate professors and lecturers missing UCAS CS associate professors, UCAS CS lecturers; 2023: UCAS CS professors, associate professors and lecturers missing UCAS CS associate professors, UCAS CS lecturers; 2024: UCAS CS professors, associate professors and lecturers missing UCAS CS associate professors, UCAS CS lecturers; 2025: UCAS CS professors, associate professors and lecturers missing UCAS CS associate professors, UCAS CS lecturers; 2026: UCAS CS professors, associate professors and lecturers missing UCAS CS professors, UCAS CS associate professors, UCAS CS lecturers |

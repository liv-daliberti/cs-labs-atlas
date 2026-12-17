# Nanjing University stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 25 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep nju` (task NJU-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: the tool found 4 statements. Hand review kept 2 (`faculty-periods.json`):
  - 刘智博 (Zhibo Liu) 2026: his homepage says "Associate Professor at School of Computer Science, Nanjing University (Jan 2026 – Present)".
  - Zhan Ma 2015: corrected from the tool's 2013 and de-duplicated, since the tool wrote the same period twice. 2013 was his Huawei R&D USA post.
    His lab page says "Associate Professor, Nanjing University April 2015 - Dec. 2019" and Professor since Dec. 2019. He is listed only in 2026,
    so this period is what covers 2016–2025.
  - Removed: 时清凯 (Qingkai Shi) 2023. The year came from the page's publication date ("发布时间：2023-09-01"), not an appointment
    statement. His listings 2023–2026 are contiguous.
- gaps: 23 PIs got reviewed `periods` in `census-overrides-school.json` from the gaps step.
  - 22 of them rest on **D-0080 department-wide capture gaps** (`interpolated_department_gap`): the Software Engineering (SE) faculty list
    has no archived capture naming anyone in 2017 (12 PIs), 2021 (14) or 2023 (16), so a PI listed by SE before and after counts as
    continuous through it (owner 2026-11-25).
  - 陈林's 2025 is a dated homepage capture.
- deep: 王帅 (2018–2025, 1 URL tried) and 陈振宇 (2017–2019, 2021, 2023, 2 URLs tried) have no dated capture naming them with a
  ladder title in those years. They got `unproven_years` + `why_unproven`, which gate 4 lists as UNRESOLVED since D-0143.
  The source ladder runs next (task NJU-S4L-1210).

**Gate 4 on main after this lands:** 2 UNRESOLVED (王帅, 陈振宇). The run's gate, on the pre-D-0143 code, counted 239 contiguous,
26 period, 2 unproven. After the hand review Shi counts as contiguous.

**For the owner:** D-0080's interpolated SE years (2017, 2021, 2023) close 22 PIs without a source naming them. That is a bridge
over a missing department-year, and the 2026-12-10 rule (D-0143, no accepted gaps) may mean you want those department-years
worked through the source ladder too (other copies, the school's other pages, dated NJU publications). Gate 4 does not list them today.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/department-gap-years.json` (new),
`reviewed/census-overrides-school.json` (23 `periods`, 2 `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/nju/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

## Source ladder (D-0143, D-0146; 2026-12-11)

Task NJU-S4L-1210. Gate 4 before: 24 UNRESOLVED (22 PIs with a D-0080 interpolated Software Institute department-year, plus 王帅 and 陈振宇).
Gate 4 after (gate with D-0146, `agent/s4-gate-interp`): **20 UNRESOLVED**, 7 period, 240 contiguous_listings. Closed: 陈振宇, 葛季栋, 任桐炜, 汤恩义.
Not closed, but 2 of 3 years closed: 骆斌 (2023 closed, 2021 open).

All Wayback queries went through the kit (`tools/school_web.py`, one shared slot; `software.nju.edu.cn` is `wayback-only` in the charter). Every cited
capture is stored in `schools/nju/raw/school-captures.sqlite` with its sha256. A whole-host prefix CDX query of software.nju.edu.cn answered 503 and was
abandoned; every query below is an exact URL.

### Department-years (Software Institute faculty list)
| year | step 1 other copies | step 2 other SE pages | step 3 publications / step 4 JSON |
|---|---|---|---|
| 2017 | exact CDX (200) of the three list URLs: Joomla `id=8&catid=4&Itemid=3` only 2016-09-02; `index.php/filing-materials/8` first 2018-09-14; `szll/szdw/index.html` none. Research-supervisor page `id=17&catid=8&Itemid=3` only 2016-09-01. | 2017-18 homepage menu leads to committees `id=6`, 师资队伍 `id=8`, 研究生导师 `id=17`. The `id=6` capture of 2017-06-18 names 骆斌, 郑滔, 赵志宏, 邵栋, 王浩然, 贝佳, 黄细良 as committee members, with no professor title. | none reached; the 2017 site is server-rendered Joomla (no JSON) |
| 2021 | `//szll/szdw/index.html` has 2022-04-15 and 2022-12-05 only; the single-slash form has 2020-04-07 then 2022 | `//szll/yjsds/index.html` (科研团队) only 2022-04-15; `//szll/index.html` none | none |
| 2023 | same: no 2023 capture under any form tried | same | none |

No department-level source exists for 2017, 2021 or 2023 in Wayback. What closed PIs is each PI's own page on the SE host (step 5), found by exact CDX of
`software.nju.edu.cn/<slug>/` for 17 slugs (the slugs the 2020/2024 SE lists link), 2016-2024:

| slug | PI | years with a 200 capture |
|---|---|---|
| luobin | 骆斌 | 2017-2024 (the two 2021 captures are empty page shells) |
| gjd | 葛季栋 | 2017-2024 |
| rentw | 任桐炜 | 2017-2024 |
| eytang | 汤恩义 | 2018, 2019, 2021-2024 |
| zt, dongshao, mxp, fenggh, fuxiao, fengliu, zzhjzbd | 郑滔, 邵栋, 潘敏学, 冯桂焕, 伏晓, 刘峰, 赵志宏 | 2024 only |
| beijia, liujia, hezhang, wangjq, qinliu | 贝佳, 刘嘉, 张贺, 王金庆, 刘钦 | none |

### Closed (dated page naming the PI with a ladder title, quoted in the override)
- **陈振宇** (all five years; `deep` tried 2 URLs and missed these):
  2017 `software.nju.edu.cn/zychen/` capture 2017-01-24 ("Ph.D. Professor ... Software Institute, Nanjing University");
  2018 and 2019: the SE roster's other copy `index.php/filing-materials/8`, captures 2018-09-14 and 2019-06-30 ("陈振宇 （教授）");
  2021 capture 2021-11-28 and 2023 capture 2023-02-03 of the same homepage ("南京大学软件学院教授、博导"). The census had missed the 2018 and 2019 roster captures.
- **葛季栋** 2017 (2017-02-07), 2021 (2021-01-26), 2023 (2023-03-30): his page says "Associate Professor in Software Institute, Nanjing University".
- **任桐炜** 2021 (2021-03-01): CV "Associate Professor, Software Institute, Nanjing University (Jun. 2014 - present)"; 2023 (2023-03-30): "Professor ... (Jan. 2022 - present)".
- **汤恩义** 2021 (2021-05-09) and 2023 (2023-12-06): "Enyi Tang Associate Professor", heading 软件学院.
- **骆斌** 2023 (2023-03-30): "骆斌教授是南京大学软件学院的主要创建人", 现任 ... 教授. His 2021 captures are empty shells, so 2021 stays open.

### Still UNRESOLVED (20), each with its `gap_ladder` in the override
- Department-year only, no PI page found: 陈佩佩, 金志权, 赵志宏, 黄细良, 费祥林, 王浩然, 黄卫华 (2017); 郑滔, 邵栋, 贝佳 (2017, 2021, 2023);
  刘嘉, 潘敏学, 张贺, 王金庆, 冯桂焕, 伏晓 (2021, 2023); 刘峰, 刘钦 (2023); 骆斌 (2021).
  For the 2017-only PIs the slug is unknown (they are not on the 2020+ lists), so step 5 was not run.
- **王帅** (2018-2025): probably two people. The CS 王帅 (computer architecture, NJU BSc 2003, NJIT PhD 2010, CS associate professor 2016-2017) and
  the IS 王帅 (准聘副教授, intelligent audio, BSc 2014 Northwestern Polytechnical, PhD SJTU 2020, formerly Tencent and CUHK-Shenzhen; live profile
  fetched 2026-12-11) share a name only. Splitting the census entry would remove the gap; no source shows one career.

## Source ladder round 2 (D-0143, D-0148; 2026-12-11)

Task NJU-S4L2-1211. Gate 4 before: 20 open (19 UNRESOLVED PIs with a department-year gap, plus 王帅). After, on this branch's files with the stale
derived census: 20 open, because 王帅 now reads "no period, listing years [2016, 2017, 2026]" until `census_build.py nju` is re-run on main (see below).
No SE PI was closed.

### 王帅 (D-0148 split)
The census mechanism for same-name different people exists: reviewed `census-name-aliases.json` `source_names` with `identity_basis.split: true` and a
profile-qualified canonical name `<name> [<profile tail>]` (SEU uses it for four 王帅/徐宁/祁磊 pairs; `census_build.reviewed_source_names` binds exact
listing rows and the builder fails closed on a duplicate display name). NJU's joined entry came from D-0127 (same Chinese name within NJU is one person
when no list prints it twice), which assumed no homonyms. The two 王帅 never share a list copy, but the sources show different careers (CS: computer
architecture, NJU BSc 2003, NJIT PhD 2010, 2016-2017 CS listings; IS: 准聘副教授, intelligent audio, NPU BSc 2014, SJTU PhD 2020, IS live list 2026).
Applied in the reviewed files:
- `census-name-aliases.json`: the one `王帅` source_names entry became `王帅 [c2640a51572]` (the three CS captures) and `王帅 [is-ws]` (the IS generalQuery row, sha256 aa1ff4e9...).
- `census-overrides-school.json`: the `王帅` entry (unproven_years 2018-2025 and its gap_ladder) is removed; after the split neither person has a gap.
- `person-website-review.json`: the cs.nju.edu.cn/swang/ review is re-keyed to `王帅 [c2640a51572]`.
Not done (generated, not hand-edited): `census-faculty.json`, `lab-websites.json` pi_keys, `audit-*.json` hashes. They need `census_build.py nju` and the downstream stage tools on main.
My dry run of the builder's name binding failed identically on the unmodified file in this worktree (heading mismatch), so the split is not machine-verified.

### Department-level dated sources for SE 2017, 2021, 2023
| source | result |
|---|---|
| grawww.nju.edu.cn 导师名单 (`/1046/list.htm`, linked from the 2017-07-10 homepage, sha256 91fd4a84...) | captured 2017-02-07, 2021-05-12 (2023-06-10 also in the CDX, not fetched after the first two were empty); the list body is `<!-- No Data -->`. Names live in the login-gated 研究生导师申报系统. Unusable. |
| grawww.nju.edu.cn home | CDX has 2017-07 and 2021 captures, none in 2022-2023; no supervisor lists linked other than the empty one. |
| yzb.nju.edu.cn | CDX only from 2024-11. |
| 招生专业目录, 学位中心, 教育部 lists | no URL with evidence found (two web searches returned no NJU list); not queried. |
| software.nju.edu.cn `/xygk/ysjl/index.html` (院史交流?) | 2022-04-15 and 2026-01-11 only. |
| software.nju.edu.cn `/zt/index.html`, `/dongshao/index.html` | 2024 onward only (rest of the slug batch not completed: Wayback CDX answered about 5 minutes per query). |
Still UNRESOLVED: the same 19 PIs and years as round 1; each `gap_ladder` year carries a "round 2" line.

**王帅 split: reverted before landing (coordinator, 2026-12-11).** The split above (`census-name-aliases.json` `split: true`, CS `王帅 [c2640a51572]`
2016–2017 and IS `王帅 [is-ws]` 2026) builds in a temp copy, and there gate 4 drops to 19. But gate 3 fails: the website register and
homes audit keys change, the IS person is a new ladder PI with no stage-3 records, and `home_departments_school.py` unions both
aliases to the IS home. Separately, `census_build nju` fails on main with the current tools: after 4d5688013 `listing_rows` drops the
50 SE Joomla rows, so 75 reviewed source_identity_groups observations read as stale. It builds only with ce09da197-era tools.
The alias, override and person-website-review changes are reverted. 王帅 stays UNRESOLVED (2018–2025), with the two-person evidence
kept in `why_unproven`. Next step: task NJU-CENSUS-DRIFT-1211 (fix the drift, then split with fresh homes/websites audits).

## Source ladder round 3 (D-0143, D-0148, D-0149; 2026-12-11)

Task NJU-S4L3-1211. Gate 4 before: 20 open (19 PIs with a D-0080 department-year gap, plus 王帅). After: **20 open**. Nothing closed, and no
`gap_year_evidence` item was added, because no source met the rule (a dated source naming the PI with a professor title).
- grawww.nju.edu.cn `/1046/list.htm` of 2023-06-10 (stored, sha256 0487f206...): the 导师名单 body is empty like the 2017 and 2021 copies. Unusable.
- Per-PI slugs mxp, fenggh, fuxiao, fengliu, beijia, liujia, hezhang, wangjq, qinliu, luobin: their CDX answers were already cached (both `slug/` and
  `//slug/index.html`). Only 冯桂焕 has a gap-year capture: `//fenggh/index.html` of 2021-10-17 (fetched now, sha256 8d595cb3...). It shows the name and
  "Software Institute" and no title (the CV is an embedded file), so it does not prove 2021. Every other slug has 2024+ captures only, or none. 骆斌's 2021
  `luobin/` captures remain empty shells.
- The 2017-06-18 SE committee page (`id=6`, stored) lists committee members with no professor title: not proof.
- 王帅: untouched (no split, as instructed). Still UNRESOLVED 2018-2025 pending NJU-CENSUS-DRIFT-1211.
Each affected `gap_ladder` year carries a "round 3" line. The 2017-only PIs have no known slug and no 2017 SE list copy exists.

## Searched-no-source sweep (D-0191, D-0193; 2026-12-17)

Task NJU-SNS-1217 (claude-s4-1217). Gate 4 before: 15 open (14 PIs with a D-0080 Software Institute department-year gap, plus 王帅 2018-2025).
Gate 4 after: **0 open** (258 contiguous_listings, 22 period, 1 searched_no_source).

**Round 4: SE homepage news (D-0151), the source kind no earlier round read.** Cached CDX answers for `software.nju.edu.cn/` list homepage
captures in 2017, 2021 and 2023; eight were fetched through the kit and stored: 2017-06-08, 2017-09-10, 2021-04-13, 2021-09-25, 2021-11-01,
2023-04-13, 2023-09-22, 2023-11-06 (the 2021-06-03 one was already stored). Each carries the 学院新闻 / 动态信息 items with printed dates.

Closed, with a source:
- **金志权 2017**: his own page on the SE host (`software.nju.edu.cn/zhiquanjin/personal.htm`, capture 2017-02-08) reads "金志权，教授". The 2016-2019
  SE faculty lists link this slug; earlier rounds only followed slugs from the 2020+ lists. Added to his period as a `profile_capture` item.
  Caveat for the owner: the CS retired-staff list (离退休人员) also names him, and the page has no appointment dates.
- **张贺 2021**: a dated SE news item of 2021-08-09 (homepage capture 2021-09-25) says "由南京大学软件研发效能（DevOps+）实验室主任张贺教授主持的...".
  Added to his period as a `dated_official_news` item.

Marked SEARCHED_NO_SOURCE (4 rounds: ladder 12-10, rounds 2 and 3 of 12-11, this news round; each year's `gap_ladder` carries all four):
骆斌 2021; 陈佩佩, 赵志宏, 费祥林, 王浩然, 黄卫华 2017; 张贺 2023; 郑滔, 邵栋, 贝佳 2017/2021/2023; 刘嘉, 潘敏学, 伏晓 2021/2023.
No archived SE faculty list exists for those years, the grawww supervisor lists are login-gated and empty, no per-person page was captured in them,
and the news round names none of these PIs with a title. 张贺's 2023: the banner "张贺教授团队..." is still on the 2023-04-13 capture but is the
same undated banner as in 2021, so it is not used.

**王帅 2018-2025 marked with 2 rounds** (ladder 12-10, plus an exact CDX of `is.nju.edu.cn/ws/main.htm`: one capture, 2025-11-27, no NJU start year;
`/ws/` none). The CS 王帅 is listed only 2016-2017 and the IS 王帅 (PhD 2020, earlier at Tencent) only in 2025-2026, so the census most likely
merges two people. Splitting them (NJU-CENSUS-DRIFT-1211) would remove the gap rather than mark it; the owner may prefer that. Marking fails closed:
no 王帅 paper of 2018-2025 is admitted.

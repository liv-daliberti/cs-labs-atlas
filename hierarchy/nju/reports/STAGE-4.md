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

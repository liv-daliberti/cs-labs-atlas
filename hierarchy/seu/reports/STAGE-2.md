# SEU Stage 2: faculty census (computing-related candidates)

Worker: `claude-seu-stage2-20261128` (queue task `SEU-STAGE2-1128`, branch `agent/seu-stage2-1128`). Gate 2 passes with 0 open items. Gates 0 and 1 also pass. The exclusion audit was done by independent reviewers who did not write the decisions.

## Candidates and how each was decided

There are 1,298 candidates in `derived/cs-related-candidates.json`: 932 from DBLP affiliation notes and 366 from the OpenAlex rule. Each candidate has one decision, keyed by its exact source id (a DBLP pid or an OpenAlex author id). That includes all 86 display names shared by two or more ids (202 rows).

### Sources

These are SEU's official sources, all stored with their sha256:

- **Doctoral admissions catalogues, 2023–2027.** These are on `gsas.seu.edu.cn` as `bsmlcx<year>/pages/js/data.js`. The catalogues for 2023–2026 were stored by the 11-23 lab hunt; this task added 2027. Every 指导教师 of every unit is listed: 2,234 people, including Latin-script names, which were rebuilt from the quotes.
  - The 2027 catalogue was published in 2026-11 and counts as a 2026 observation.
  - The master's catalogues (`ssmlcx2022`–`2027`) name no supervisors.
  - The 2016–2022 doctoral catalogues survive in Wayback only as empty ASP.NET query forms.
- **Current unit directories.** These cover CS, Cyber, Automation, Information Science, ISE and IC.
  - Script-built pages were read from rendered DOMs.
  - The Cyber staff page gives each person's rank section: 正高, 副高, 中级 or 博士后.
  - The Automation cards carry 博士生导师 / 硕士生导师 tags.
- **The CS census.** These are the CS listings for 2016–2026: 218 people.
- **Existing PI identity bindings.** These are `dblp-ids.json`, `openalex-identity-review.json` and `pis.json`.

### Rules

The rules are recorded as `rule_stage2` in the review file.

- **Identity.** A candidate is matched to an SEU person by pinyin, using every reading of each character, including polyphonic surnames such as 翟, 曾 and 乐.
  - The match must be compatible with the SEU unit that the candidate's own record names. For DBLP that is the affiliation note; for OpenAlex it is the raw affiliation strings in the local sweep.
  - If the unit is known and shared, the basis is `unit_and_name`.
  - If the unit is unknown and the name is unique in the corpus, the basis is `unique_pinyin_school` (D-0010, medium confidence).
  - If two or more SEU people are compatible, the row is `identity_collision`.
  - If several source ids resolve to one person, only the unit-matched records keep the decision.
- **PI basis (D-0009).** A PI needs PhD advising or an own lab: a 指导教师 row in a doctoral catalogue, or a doctoral-supervisor statement. A master's-supervisor tag alone is `faculty_no_pi_evidence`.
- **Computing.** A candidate counts as computing in any of these cases:
  - a whole-computing unit: 009 CS/Software/AI, 086 Cyber or ISE;
  - the person's own catalogue row (three or fewer supervisors named) is under a computing doctoral major (0812, 0835, 0839, 0854 computing tracks, 1405);
  - the home unit is a computing unit;
  - a strict majority of the person's own directions are computing.

  Two kinds of case are not computing:
  - communications, signal processing and control-only directions (D-0049);
  - computing that appears only in shared programme rows. These are recorded as `faculty_not_computing` with `reason_code = borderline_group_direction` and listed below for the owner.

### Decision counts

| Decision (rows of this review) | Rows |
|---|---:|
| `census_alias`: a bound id, or the unique pinyin of an existing PI | 151 |
| `accepted`: new PI, in `census-additions.json` with `added = stage2_20261128` | 35 |
| `faculty_not_computing` | 302 |
| `faculty_no_pi_evidence` | 19 |
| `research_or_other_rank` | 11 |
| `not_faculty_listed` (postdoc sections) | 14 |
| `excluded_unresolved` | 767 |

Eleven older lab-hunt holds that are named in the catalogue were superseded by catalogue decisions. Each keeps its old decision under `supersedes`. In the review file as a whole there are 768 `excluded_unresolved` rows:

- 710 `no_source_covers_window`;
- 57 `identity_collision`;
- 1 `computing_hand_review_pending`, which is 刘新宁 (IC, deferred by the owner).

None of these is a finding that the person is not faculty.

## New PIs (35)

The appointment years are the catalogue admission years in the window.

- **CYBER:** 刘庆山, 郭涛, 李涛, 虞文武, 赵霄宇, 卢剑权, 梁金玲, 李古月, 时欣利, 许文盈, 秦中元, 李守伟.
- **MATH:** 赵昕, Simone Baldi, 付俊杰, 陈都鑫, 林文松, 刘国华.
- **EE:** 王琦, 顾伟, 汤奕, 黄学良, 陈中.
- **RADIO:** 周琳, 康维, 邹采荣.
- **MECH:** 殷国栋, 张志胜, 夏志杰, 史金飞.
- **TRANS:** 刘志远, 童峥.
- **INSTR:** 李潍. **BME:** 周光泉. **EM:** 薛巍立.

Cross-appointed people keep their home unit in `departments` and their other units in `also`. None of them has a DBLP or OpenAlex binding yet beyond the candidate id. Stage 5 binds them. The pinyin rule (never `STEP=ids` on a Han-named school) applies.

## Exclusion audit

1. **Draw 1** used seed `10a7d1a55b3d`: 50 rows from a population of 769. The reviewer was `claude-seu-stage2-auditor-20261129`.
   - The first pass was generic, so it was sent back for per-person reads before anything was recorded.
   - The result was 49 pass and 1 fail. The failure was **Qing Lu** (卢青), a doctoral supervisor in the BME school (011).
   - The cause was a class bug: unit names written "Sciences & … Engineering" were not recognized, and the Child Development and Learning Science key lab was not tied to the BME school.
   - The original record is kept unchanged as `reviewed/audit-excluded-draw1-20261129.json`.
2. **Class repair.** The fix changed 10 rows. Qing Lu left the excluded class and nine other exclusions now name their unit.
   - Qing Lu's own directions are half computing: 医学人工智能 and 脑机接口, out of four. She is therefore recorded as borderline `faculty_not_computing`.
   - The reviewer's profile quote, about developing AI/ML diagnostic systems, came from a fetch tool's extraction. The site's WAF blocked a raw copy. The owner decides whether she is computing.
3. **Draw 2** used the fresh seed `seu-classfix-20261129-b9402163`: 50 rows from a population of 768, with only 3 rows overlapping draw 1. The reviewer was `claude-seu-stage2-auditor2-20261129`, a new reviewer.
   - Each of the 50 rows has its own checks, and 13 cite primary URLs.
   - The result was 50 pass and 0 fail.
   - Two rows are already census PIs held under a second DBLP id: **Jun Tao** = 陶军, and **Yun Wang** pid `-2` = 汪芸, a split DBLP profile of census pid `-41`. Stage 5 should bind those split records.
   - The reviewer's least-sure row is Yu Han (韩雨, Transportation, AI-based traffic control). It was judged transport and control engineering.

## Hosts

- The charter gained 15 hosts, and `school_hosts.py` reports 24 hosts with 0 inconsistent. The new hosts are:
  - the graduate school, admissions office and IC;
  - the university home page, used for its unit index;
  - the AI, Software and Future Technology schools;
  - Math, Mechanical, Electrical, Instrument, Economics & Management, Transportation, BME and Electronic Science.
- `gsas.seu.edu.cn` is held as `use = "none"`. Its robots.txt answers with a 302 to `/logon`, the applicant system's front page, and D-0034 covers only a redirect to the home page.
  - The 11-23 lab hunt read it, and this task fetched the 2027 catalogue from it before the host was registered.
  - No further requests will be made until the owner confirms. The stored bytes stay the evidence.
- A malformed Cyber URL (an unescaped `&amp;`) drew a 403 from `cyber.seu.edu.cn`. As the rules require, the fetcher stopped contacting that host. The remaining Cyber profiles were read from Wayback captures.

## Limits and open items for the owner

- **No source for 2016–2022.** There are no supervisor lists for those years, and no captures of non-CS unit directories before 2023.
  - Retired and departed supervisors therefore stay `excluded_unresolved`. Examples are Shumin Fei, Lianfeng Shen, Xianzhong Dai and Yu-Ping Tian.
  - Most of them are in control, communications or signal processing.
- **70 borderline rows** with `reason_code = borderline_group_direction` are decided as not computing, among them 陆卫兵 (overridden by hand). The owner may overturn any of them. Examples:
  - transportation people in big data or ITS: 冉斌, 王炜;
  - industrial AI in Mechanical Engineering: 窦建平, 温海营;
  - instrument people in HCI or VR: 宋爱国, 朱利丰;
  - Math people in complex networks: 曹进德;
  - Information Science people in communications plus AI: 郑文明, 杨绿溪;
  - 卢青;
  - 陆卫兵, whose own Cyber-major row is EM and communications security.
- **Main's dirty alias split.** Main's checkout has another session's uncommitted `census-name-aliases.json` and `census-overrides-school.json` edits. These split 徐宁, 王帅 and 祁磊 into profile-qualified rows.
  - This branch builds from the committed versions, so its isolated `census_build` gives 92 base PIs against main's 95.
  - This task did not touch those files.

## Files

- **Review and additions:** `reviewed/cs-related-review.json` (decisions; `stage2_sources` is the shared source manifest, sha256 in `stage2_sources_sha256`) and `reviewed/census-additions.json`.
- **Audits:** `reviewed/excluded-unresolved-audit.json` (draw 2 and its verdicts) and `reviewed/audit-excluded-draw1-20261129.json`.
- **Scripts and intermediates:** `scratch/seu-stage2-1128/` holds the scripts (`scripts/`: corpus, triage, decide, write_review, fetch and parse), the corpus, the review packets and the verdicts.

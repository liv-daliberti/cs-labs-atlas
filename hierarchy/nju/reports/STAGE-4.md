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

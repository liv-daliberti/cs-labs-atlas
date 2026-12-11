# Technion stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep technion` (task TECHNION-S4-1210, coordinator claude-s4-1210).
This run used the tools as they stood before D-0146 (2026-12-11), so the gaps step still wrote D-0080 department-year interpolations.
Gate 4 on main's current code reads those as UNRESOLVED.

- extract: 5 statements were found, and 3 were kept in `faculty-periods.json`. Yitzhak Birk ("on the faculty of the Electrical
  Engineering Department at the Technion since October 1991"), Shie Mannor (2008), Yuval Filmus (joined Technion CS in 2015).
  Two were removed by hand:
  - Isaac Keslassy 2025: the page names a 2025–2027 sabbatical at UC Berkeley, not an appointment start.
  - Igal Sason 2021: a secondary appointment in the Faculty of Mathematics, not the start of his ECE appointment.
- gaps: the ECE people page (webee/ece.technion.ac.il/people/) has no Wayback capture dated 2018, 2019 or 2020
  (`department-gap-years.json` records the CDX queries). 17 of 30 PIs got a `periods` entry in `census-overrides-school.json`.
  Each one bridges 2018–2020 with `interpolated_department_gap` evidence next to dated listings (2016 and 2026) and, for some, a 2021
  homepage capture. Under D-0146 those 2018–2020 years are still gaps.
- deep (second look over the PIs' homepages and profile-URL variants): 12 PIs got `unproven_years` and `why_unproven`
  (2018–2021, or 2019–2021 for Tomer Michaeli). No CDX lookup failed, so no redeep round ran.
  The deep step skipped the interpolated PIs (pre-D-0146 `fetch_needed`), so their years have not had a per-PI search yet.

**Gate 4: FAIL, 28 UNRESOLVED** (3 period, 128 contiguous listings). 16 are department-year gaps 2018–2020 (D-0146) and 12 are
searched gaps 2018–2021. All 28 are ECE faculty and share one hole: no archived ECE faculty list from 2018–2020 (2021 for some).
Gate 3 still passes. Next: the source ladder (task TECHNION-S4L-1210). Start with other copies and URL eras of the ECE faculty list
and dated Technion catalogs for those years.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/department-gap-years.json`
(new, CDX search log), `reviewed/census-overrides-school.json` (17 `periods`, 12 `unproven_years`).

**Not done here:** no census or build was re-run.

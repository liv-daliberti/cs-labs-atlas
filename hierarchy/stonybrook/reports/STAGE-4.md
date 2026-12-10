# Stony Brook stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 2 open items:
two PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep stonybrook` (task STONYBROOK-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`); neither open PI has a listed homepage, so nothing was fetched.
- extract: 6 periods from the PIs' own appointment statements (`faculty-periods.json`: Stanley Bak 2020, Xiaojun Bi 2017, Hong Qin 1997,
  R. Sekar 2006, Susan Brennan 1990, Shan Lin 2014). No closing statements, so no `faculty_end_moved` evidence. Hong Qin's 1997 start was
  checked by hand: his biography says he was an Assistant Professor at Stony Brook from September 1997. The 133 holds are PIs without an
  appointment statement on a stored page. All of them are settled by contiguous listings or by a period, so none needs action.
- gaps / deep: George Teodoro (gap years 2017, 2018, 2023) and Rajarsi Gupta (2023) were searched on 16 URLs each: homepages, BMI profile-URL
  variants across URL eras, and unit listings. No dated capture names them with a ladder title in those years. Both got reviewed `unproven_years`
  and `why_unproven` in `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - The first deep pass hit Wayback 503s on 4 CDX lookups, so Gupta's deep look was re-run when Wayback answered again. Same result: 2023 unproven.

**Gate 4: PASS** (83 contiguous listings, 41 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/census-overrides-school.json` (two `unproven_years` entries).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/stonybrook/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

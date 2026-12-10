# UC Irvine stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 4 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep uci` (task UCI-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`). The pages the open PIs needed were already stored.
- extract: no PI's stored pages state an appointment year at UCI, so `faculty-periods.json` is an empty list. The 262 holds are
  PIs without such a statement. All of them are settled by contiguous listings or by a period, so none needs action.
- gaps: dated Wayback captures closed some listing-gap years: Zhongping Chen 2021–2025, Gultekin Gulsen 2020–2022 and Sabee Molloi 2020
  (`gap-year-evidence.json`).
- deep (second look over 16–24 URLs per PI: homepages, profile-URL variants across URL eras, person-supplied URLs):
  - Zhongping Chen (2019–2025) and Gultekin Gulsen (2019–2022): every gap year proven by a dated capture naming them as Professor.
    Each got a reviewed `periods` entry in `census-overrides-school.json` (start 2016, the first listing; no end claimed).
  - Mizuko Ito (2021–2025) and Sabee Molloi (2017, 2019, 2020): no dated capture names them with a ladder title in those years.
    Both got reviewed `unproven_years` and `why_unproven`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers
    at build time.
  - Wayback answered 503 often during this run. Every back-off recovered before its PI's result line, so no deep look was cut short.

**Gate 4: PASS** (237 contiguous listings, 2 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new, empty: no appointment statements), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (Chen and Gulsen `periods`; Ito and Molloi `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/uci/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

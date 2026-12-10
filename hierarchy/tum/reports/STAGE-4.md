# TUM stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 4 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep tum` (task TUM-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: 3 periods from the PIs' own appointment statements (`faculty-periods.json`: Arndt Bode 1987, Jan Křetínský 2015,
  Ruben Mayer 2020). Křetínský's "2015 to 2021" range was not used as an end, because he is listed again in 2023 (the tool's `endNote`).
  No `faculty_end_moved` evidence. The 175 holds are PIs without an appointment statement on a stored page. All of them are settled by
  contiguous listings or by a period, so none needs action.
- gaps: dated Wayback captures of the department professor lists and the PIs' profile pages were checked for the listing-gap years.
  Rolf Witzmann's 2024 and 2025 were closed by captures of his TUM profile, which became a reviewed `periods` entry (start 2023, no end).
  Peter Hubwieser's 2018 was closed. `department-gap-years.json` records the INF list pages tried for 2024 and 2025.
- deep: Peter Hubwieser (2019–2021, 18 URLs) and Ernst Mayr (2018–2020, 19 URLs) were searched on homepages, profile-URL variants
  across URL eras and unit listings. No dated capture names them with a ladder title in those years. Both got reviewed `unproven_years`
  and `why_unproven` in `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - Wayback answered 503 often during this run. Every back-off recovered before its PI's result line, so no deep look was cut short.

**Gate 4: PASS** (159 contiguous listings, 7 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**For the owner:** Witzmann's TUM profile says "Professor im Ruhestand seit 01.10.2023" (retired), and the 2024 and 2025 captures are
the same profile page. The gap years are bridged the same way as his 2023 and 2026 listings. Stage 3 admitted him as a PI with that
listing, and this run did not revisit that.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/department-gap-years.json` (new),
`reviewed/census-overrides-school.json` (Witzmann `periods`; Hubwieser and Mayr `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/tum/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

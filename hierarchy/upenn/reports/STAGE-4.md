# Penn stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 6 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep upenn` (task UPENN-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: the tool found 3 statements. Hand review kept 1 of them (`faculty-periods.json`): Yuting Wei 2021, from her Wharton
  profile ("Assistant Professor ... University of Pennsylvania, 2021-present"). Two were removed:
  - Ali Jadbabaie 2008: the quote is about his former postdoc Victor Preciado ("2008-2012, currently an assistant professor of
    Electrical and Systems Engineering at University of Pennsylvania"), not about Jadbabaie. The period also claimed no end, so it would
    have bridged him past his move from Penn. His listings (2016–2017) are contiguous.
  - Danaé Metaxa 2026: the year came from a dated news item ("06/2026 - I am recruiting another postdoc"), not from an appointment
    statement. Their listings (2023–2026) are contiguous.

  No `faculty_end_moved` evidence. The 183 holds are PIs without an appointment statement on a stored page. All of them are settled by
  contiguous listings or by a period, so none needs action.
- gaps: Jan Van der Spiegel's 2021 was closed by a dated capture (`gap-year-evidence.json`); no other gap year was.
- deep (second look over 8–33 URLs per PI: homepages, profile-URL variants across URL eras, person-supplied URLs): no dated capture
  names these PIs with a ladder title in their gap years. Each got reviewed `unproven_years` and `why_unproven` in
  `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - Li-San Wang (2020, 2021) and Jan Van der Spiegel (2020, 2021).
  - Linda Zhao, Michelle J. Johnson, Edgar Dobriban and Bhaswar B. Bhattacharya (2018 each). Three of the four are Wharton Statistics,
    so the shared 2018 gap is most likely a missing 2018 department-list capture, not four real absences.
  - No CDX lookup failed in the deep step, so no deep look was cut short.

**Gate 4: PASS.** The run's gate counts were 147 contiguous listings, 3 with a reviewed period, 6 gap_reviewed_unproven and 0 open.
After the two removals Jadbabaie and Metaxa count as contiguous listings instead: 149, 1, 6, 0 open. Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (six `unproven_years` entries).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/upenn/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

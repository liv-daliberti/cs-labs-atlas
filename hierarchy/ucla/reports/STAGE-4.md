# UCLA stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 5 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep ucla` (task UCLA-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: 2 periods from the PIs' own appointment statements (`faculty-periods.json`): Kai-Wei Chang 2017 and Ricky K. Taira 1989.
  Taira was corrected by hand. The tool read 1988 from his UCLA postdoc (1988–1989), but the same bio says he became a Visiting
  Assistant Professor in 1989. No `faculty_end_moved` evidence. The 209 holds are PIs without an appointment statement on a stored page.
  All of them are settled by contiguous listings or by a period, so none needs action.
- gaps: no listing-gap year was closed by the department-list captures (`gap-year-evidence.json` records what was tried).
- deep (second look over 8–17 URLs per PI: homepages, profile-URL variants across URL eras, person-supplied URLs):
  - Jason Cong (2024) and Sriram Sankararaman (2023): the gap year was proven by a dated capture. Each got a reviewed `periods` entry in
    `census-overrides-school.json`; the start is a lower bound and no end is claimed. Periods add to the listing years, so they do not shorten a window.
  - Hongjing Lu (2018, 2019), P. Jeffrey Brantingham (2025) and Jeff Burke (2019–2025): no dated capture names them with a ladder title
    in those years. Each got reviewed `unproven_years` and `why_unproven`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges
    their papers at build time.
  - No CDX lookup failed in the deep step, so no deep look was cut short.
- Jason Cong's two census rows ("Jason Jingsheng Cong" and "Jingsheng Jason Cong") are already merged into one PI in `pis.json`.
  The tools looked at each row's own listing years, which is why his gaps show as 2023 under one name and 2024 under the other.
  The merged listings cover every year 2016–2026.

**Gate 4: PASS** (169 contiguous listings, 4 with a reviewed period, 3 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (Cong and Sankararaman `periods`; Lu, Brantingham and Burke `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/ucla/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

## Source ladder (D-0143, 2026-12-10)
Gate 4 before: 3 UNRESOLVED PIs (Hongjing Lu 2018-2019, P. Jeffrey Brantingham 2025, Jeff Burke 2019-2025). After: 0 open (period 7, contiguous 169).

Steps 1, 2 and 4 were not needed beyond what `deep` already tried (16, 16 and 8 per-person URLs); the three gaps are not roster-page gaps of the CS/ECE/STAT/MATH department rosters but listings in a different General Catalog chapter (the PI's other unit), so step 3 (dated registrar catalogs, D-0109 source) closed all of them. The department sites www.cs.ucla.edu etc. stay unused (robots name ClaudeBot). catalog.registrar.ucla.edu robots: `User-agent: *` Allow.

| Department-year | Source (step 3) | PIs closed |
|---|---|---|
| Psychology 2018, 2019 | General Catalog 2018-19 (PDF created 2018-07-12) and 2019-20 (2019-08-01), Professors: "Hongjing Lu, PhD" (stored PDFs already in the store) | Hongjing Lu |
| Anthropology 2025 | General Catalog 2025-26 Anthropology roster, rendered 2026-12-10 (js_render, dom sha 5507aa94...), Professors: "P. Jeffrey Brantingham, PhD" | P. Jeffrey Brantingham |
| Theater 2019-2025 | Catalog 2019-20, 2020-21, 2021-22 PDFs and rendered 2022-23..2025-26 Theater rosters: "Jeffrey A. Burke, MS, MFA, in Residence" (2019-2023), "Jeffrey A. Burke, MS, MFA" (2024-2025) | Jeff Burke |

An edition counts for the calendar year its academic year starts in (tool convention). Jeff Burke: the in-residence series is the same as his 2018 source (Professor-in-Residence) and the census rank is `research`, not ladder; identity rests on name form, school and rank (no cross-reference printed). New captures (5 rendered pages) are in the ucla capture store, job 32819153.

Still UNRESOLVED: none.

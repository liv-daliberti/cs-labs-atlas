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

## Source ladder (D-0143, 2026-12-10)

Task UCI-S4L-1210. Gate 4 before: 2 UNRESOLVED (Ito, Molloi). After: 1 UNRESOLVED (Ito).

**Sabee Y. Molloi (EECS home; Radiological Sciences and Biomedical Engineering also) 2017, 2019, 2020: closed.**
- The EECS catalogue page prints only a person's primary department in 2017-2020, so it omits him; the all-campus `/faculty/` list starts 2020-07.
- Step 2, other department page: the Biomedical Engineering catalogue page (catalogue.uci.edu, robots-allowed) prints "Sabee Y. Molloi ... Professor of Radiological Sciences; Biomedical Engineering" in the 2017-05-09 and 2019-10-05 captures (sha256 e9ddfb80..., 02d7fab8...).
- 2020: the 2020-07-14 capture of `/faculty/` already in `gap-year-evidence.json` (sha256 d9bfe962...) holds.
- A reviewed `periods` entry (start 2016, no end) cites all three. The Radiological Sciences catalogue page has no captures 2017-2020 in the Wayback CDX.

**Mizuko Ito (Informatics; Professor in Residence series as in her listed years) 2021-2025: still UNRESOLVED.**
- Step 1: no stored catalogue capture of the ICS page (2020-11 to 2026-07) or of `/faculty/` (2020-07 to 2026-04) names her; she reappears in the 2026-10-06 `/faculty/` capture. Her listings end with the 2020-06 ICS page.
- Step 2: School of Education catalogue captures of 2021-04-12, 2021-08-15 and 2021-11-27 do not name her (2022-2025 Education captures exist but were not fetched: the three fetched show the page no longer carries her, and Wayback fetches ran about 2-3 minutes each).
- Step 3: archived catalogue editions sit under `/previouseditions/`, which catalogue.uci.edu robots disallows; the ICS hosts name ClaudeBot (use = none).
- Step 4: no browser-built list. Her `gap_ladder` records this.

**Gate 4 now:** 237 contiguous, 3 reviewed periods, 1 gap_unresolved.

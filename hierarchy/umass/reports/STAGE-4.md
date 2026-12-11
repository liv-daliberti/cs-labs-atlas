# UMass Amherst stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep umass` (task UMASS-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: no appointment statement on a stored page gave a period (`faculty-periods.json` is empty). The holds are PIs settled by
  contiguous listings or by a period, so none needs action.
- gaps (dated captures of the CICS faculty directory, `people/tenure-and-teaching` and `about/directory`; `gap-year-evidence.json`):
  - Closed with a reviewed `periods` entry in `census-overrides-school.json` (start = first listing year, no end claimed):
    Cindy Xiong Bearfield (2024), Jie Xiong (2021, 2022), Mohit Iyyer (2021, 2022), Tauhidur Rahman (2021, 2022).
    Every quote names the PI with a ladder title on a CICS directory capture dated in the gap year.
  - Partly closed: for 10 PIs the same directories prove 2017 and 2019 (and 2021, 2022, 2024 where those are gaps), but no CICS
    directory capture is dated 2018. 2018 is therefore the one department-year left open for all of them.
- deep (second look over 16–17 URLs per PI): no dated capture names any of the 10 with a ladder title in 2018. Each got `unproven_years`
  and `why_unproven`. No CDX lookup failed, so no redeep round ran.
- No interpolated (D-0080) evidence was written: the gate's D-0146 check finds no department-year-only years.

**Gate 4: FAIL, 10 UNRESOLVED** (24 period, 87 contiguous listings). Gate 3 still passes.
Kalogerakis, Miklau, Immerman, Gill, Grupen, Rui Wang, Diao, Mazumdar, Saha, Guha. The gate message lists every gap year because
`proven_years` reads only `deep-gap-evidence.json`. The years that `gap-year-evidence.json` already proves (2017, 2019, 2021, 2022,
2024) are real, so the year to close is 2018. Next: the source ladder (task UMASS-S4L-1210).

**Files:** `reviewed/faculty-periods.json` (new, empty), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (4 `periods`; 10 `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/umass/derived.

**Not done here:** no census or build was re-run.

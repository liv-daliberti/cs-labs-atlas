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

## Source ladder (D-0143, 2026-12-10)

Task UMASS-S4L-1210. The open items were one department-year: **2018, CICS (Computer Science)**, for all 10 UNRESOLVED PIs. Every
other gap year of those PIs is already proven by dated CICS directory captures in `gap-year-evidence.json`.

**Step 1, other copies of the 2018 roster.** Exact CDX lookups for 2018 returned no 200 capture of any of these on `www.cics.umass.edu`
(http and https): `/faculty/faculty-directory`, `/people/tenure-and-teaching`, `/people/faculty`, `/people/all-faculty-staff`,
`/people/research`, `/people/staff`, `/people/adjunct`, `/people/emeritus`, `/about/directory`, `/research/people`, and the per-PI
`/faculty/directory/<last>_<first>` and `<last>-<first>` slugs for all 10 PIs. Only the `/faculty/directory/<slug>` era is archived in 2018,
for five other faculty (Haas, Levine, Sheldon, Siegelmann, Towsley).

**Step 2, other department pages from 2018 (closes it).** The 2018 site menu links `/research/area/<area>`, a faculty-by-research-area page
whose "Faculty" block lists "Name, Rank". All were captured at 2018-10-11 (one at 2018-10-24, `/faculty/machine-learning`) through the kit
and stored in `schools/umass/raw/school-captures.sqlite`:
- theoretical-computer-science: Neil Immerman, Professor; Arya Mazumdar, Assistant Professor; Barna Saha, Assistant Professor.
- data-management: Gerome Miklau, Professor; Yanlei Diao, Associate Professor.
- robotics-computer-vision-and-graphics: Evangelos Kalogerakis, Assistant Professor; Roderic Grupen, Professor; Rui Wang, Associate Professor.
- security-and-privacy: Arjun Guha, Assistant Professor.
- Phillipa Gill is on no 2018 area page (networking and distributed systems lists nine others, not her). Her own homepage capture
  `people.cs.umass.edu/~phillipa/` dated 2018-03-03 has the title "Phillipa Gill, PhD" and says "I am an assistant professor of
  computer science at the University of Massachusetts -- Amherst." This is recorded as `profile_capture` (self-description on a dated
  capture, not a department list); see owner question in the report.

**Steps 3 and 4.** Not needed for the closed PIs (no catalog or JSON feed was searched).

**Closed (all 10):** each got a reviewed `periods` entry `override_period_ladder_umass_<name>` (start = first listing year, no end claimed)
citing the 2018 capture plus the existing `gap-year-evidence.json` captures for their other gap years; `unproven_years`/`why_unproven`
were removed and `gap_ladder` added. Every cited sha256 was re-checked against the capture store (35 items, 0 missing).

**Gate 4: PASS, 0 UNRESOLVED** (before: 10; 34 period, 87 contiguous listings), run with `gate4_wt.py umass <worktree>`.

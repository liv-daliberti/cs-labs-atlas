# Cornell onboarding, stage 4 (appointment periods), submitted 2026-11-25

Charter: `[periods].school_regex` (Cornell University/Tech/Weill Cornell Medicine, Qatar excluded) and `profile_patterns` for cs, infosci, stat, tech and duffield profile pages (commit 03ef6f0d). `atlas stage-gate cornell 4 --run --submit --from-worktree`: periods-fetch **32546302** (running) -> extract **32546303** -> gaps **32546304** -> extend **32546305** -> truncated **32546306** -> deep **32546307**, then the `holds` hand step. The stage-4 gate already passes on the listings alone (159 PIs with contiguous listing years). Submitted while units 32542564 was still on Wayback, because units would otherwise block it for days; periods-fetch reads PI homepages live. Holds: none known yet.

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 8 UNRESOLVED PIs (24 PI-years). After: 2 PIs (3 PI-years). No gap was accepted.

**Closed (6 PIs).** The first pass read only per-person pages. Dated 2023-2025 department rosters were already in the capture store (the `MATH` and `PSYCH` roster captures and the `gap:` captures) and name the PIs with a Professor title (kind `department_roster_other_copy`, ladder steps 1-2):
- Mathematics faculty page: Vladimirsky 2023-2025, Connelly 2023-2025, Healey 2024-2025 (captures 2023-02-05/03-27, 2024-02-27, 2025-01-05).
- Psychology faculty page: Anderson 2023-2025, Reyna 2023-2025 (captures 2023-03-24, 2024-04-14, 2025-01-19).
- C. Richard Johnson 2019-2025: his own Cornell Tech profile page (tech.cornell.edu/people/c-richard-johnson-jr/), a URL era `deep` did not try, fetched through the kit once per year (2019-10-21 ... 2025-08-10), each stating the Hedrick Senior Professor of Engineering in Electrical and Computer Engineering title. The PI-basis listing of 2026 for him (psychology roster) is a mis-parse of "SC Johnson" text and is not used as evidence.
Why the first pass missed the rosters: the gap check keyed on per-person pages; the roster captures were stored but never read for these names. Worth a check on other schools.

**Still UNRESOLVED (2 PIs, 3 PI-years).**
- John M. Abowd 2023, 2024: Information Science and Statistics rosters of those years (11 captures) do not list him; 2025-2026 directory says Professor Emeritus with no retirement date (D-0148 needs a dated statement). Steps 3-4 found nothing stored.
- Richard H. Rand 2025: Mathematics roster 2025-01 no longer lists him; Duffield MAE 2026-01 says Professor Emeritus, undated.
Not tried: a dated Cornell retirement notice or faculty-senate memorial for either; the Wayback slot answered one fetch per ~3 minutes.

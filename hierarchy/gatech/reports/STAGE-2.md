# Georgia Tech stage 2: faculty census

2026-11-28, worker `codex-three-stage2-20261128`, independent reviewer
`codex-three-stage2-audit-20261128`. Stage 2 passes with zero open items and
zero unexplained chain-coverage rows. This replaces the earlier absence-based
review; uncovered historical appointments remain explicit uncertainty.

The 545 generic absence assertions and twenty source-specific identity-collision
rows were reconciled as unresolved exclusions. Two charter-specific negative
decisions retain their evidence. The independent fixed sample used seed
`fb35d916c3f5`, 565 exclusions at draw, and fifty judgments: 48 pass, two fail.
Both failures were repaired and independently checked; 563 exclusions remain.

- Deepak Divan is the existing canonical Deepakraj M Divan. Dated official
  July 2024 professor evidence qualifies this existing census row; a separate
  April 2024 university article bridges the names. The questionable old core
  DBLP assignment was cleared. No duplicate faculty person or new author ID.
- Jason Zutty has an official Senior Research Engineer appointment in
  2020–October 2021 and named undergraduate research supervision of Youssef
  Elmougy during 2020–2021. This supports `advises_students`, with research
  rank preserved. It does not assert PhD supervision or a ladder appointment.

The incremental census refresh preserves all 1,366 existing core people and
qualifies 349 core PIs (previously 348). Source-only additions increase from
110 to 111; the collection contains 1,477 people. The earlier raw annual
listing inputs are unavailable after relocation, so the refresh uses retained
2024 evidence for Divan and preserves the other core rows. The normal
listed-not-in-census cross-check found zero missing PI candidates.

All new rank and PI-basis quotes replay against exact retained originals.
Reviewed inputs include source hashes, dates, supervision context, and explicit
identity holds. Audit originals, verdicts, repair verification, and census
promotion hashes are retained under `scratch/three-stage2-20261128`.

The native package remains unchanged at 456 PIs; stage 3 must integrate the
census corrections. Later-stage traps still report four stale gate receipts
and 188 native PIs with boilerplate few-student reasons. These are outside
this stage-2 repair; the later stages are not claimed to pass.

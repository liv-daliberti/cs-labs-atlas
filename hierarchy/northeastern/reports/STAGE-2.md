# Northeastern stage 2: faculty census

2026-11-28, worker `codex-three-stage2-20261128`, independent reviewer
`codex-three-stage2-audit-20261128`. Stage 2 passes with zero open items,
zero unexplained chain-coverage rows, and zero onboarding traps.

The independent reviewer read the fixed fifty-row sample using the existing
seed `8ea5521ab613`, population 554: 48 pass and two fail, both repaired
and independently verified. The old five-failure receipt from the shared
checkout and the unsupported generic pass receipt are preserved in
`audit-stage2-history.json`; neither substitutes for this source-based review.
The remaining 552 unresolved exclusions are bounded uncertainty, not absences.

- Surendra M. Gupta: the official 2018–2019 MIE annual report, physical page 15,
  establishes a 2019 Professor appointment and stochastic/simulation modeling.
  Original PDF reading order was verified. Current emeritus status does not
  erase the 2019 observation.
- Erica Kleinman: the official CAMD profile establishes Assistant Research
  Professor, Ghost Lab co-directorship, and UX of AI/learning/games. This is a
  current research-rank `own_group` admission, without historical backdating.
- Dana H. Brooks: the broader review corrected a blanket research-rank negative.
  Official 2019 Research Professor evidence and the dated July 2022 PhD-proposal
  page naming him advisor establish `advises_phd`. The observations remain
  separate; no continuous appointment interval is invented.

All three are source-only additions with author-ID activation held. The normal
census refresh preserves 614 core people and 175 core PIs; additions increase
from 80 to 83 and the collection from 694 to 697 people. Nine existing reviewed
hand-source rows were retained and independently rehashed. The aliases schema
and thirteen year-proof observation fields were normalized without changing
underlying merges or observation dates.

The normal missing-PI cross-check has five explained rows: three navigation or
title fragments, plus William Kantor and Erik-Oliver Blass. These two have actual
research-roster entries but no retained in-window own-group/advising proof;
their source-specific holds do not assert nonfaculty status.

All new rank, scope, and PI-basis quotes replay against retained originals.
Audit source receipts, verdicts, repair verification, navigation verification,
and promotion hashes are in `scratch/three-stage2-20261128`. The native package
remains at 252 PIs; stage 3 must integrate the three source-only additions.

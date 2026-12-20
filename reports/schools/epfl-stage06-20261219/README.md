# EPFL stages 0–6: first repair batch (2026-12-19)

The owner requested school-by-school work in the table's order. EPFL comes first; CMU follows only after EPFL's stages 0–6 pass. This directory preserves the current EPFL baseline and a first, unadmitted student-repair batch.

## Verified baseline

A read-only live gate evaluation confirms stages 0, 1, 2, 3, 4 and 5 pass with zero open items. Stage 6 fails because the canonical `student-recall-check.json` is absent. These results are in `live-gates-baseline.json`; the earlier recorded gate files are stale and are not the basis of this report.

The frozen November 29 diagnostic sample still matches the current `pis.json` and `students.json`. Recomputing it reports:

| Recall measure | Measured | Required |
| --- | --- | --- |
| Strict recall on readable PIs (R1) | 0.659 | >= 0.90 |
| Unverifiable share (U) | 0.467 | <= 0.60 |
| Estimated current-PhD recall (R2) | 0.311 | >= 0.35 |
| Names eligible / matched | 145 / 94 | — |

That worksheet has 30 PIs, including 16 readable PIs and 14 unverifiable PIs. Its independent signoff is blank. It cannot be promoted as a passing recall record. The 51 unmatched names include possible aliases and unresolved school affiliations, so they are not all established missing people.

## Prepared repairs

`proposed-student-repairs.json` contains 45 proposed membership additions across eight labs. Every main quote and original HTTP-200 source hash was checked against the saved recall captures. Current membership uses the original capture year; explicit dated entries retain their printed years. A current observation does not establish programme start or personal advising. Proposed identities remain lab scoped, preserving separate PI–member pairs.

| PI | Proposed memberships |
| --- | --- |
| Adrian M. Ionescu | 17 |
| Bernard M. E. Moret | 1 |
| Denis Gillet | 1 |
| Dimitri Van De Ville | 9 |
| Mahmut Selman Sakar | 7 |
| Michael Unser | 6 |
| Philippe Schwaller | 2 |
| Ralf W. Seifert | 2 |

`held-student-claims.json` preserves six unresolved claims: three Arnon members not individually located between EPFL and Weizmann, and three possible aliases requiring source-bound identity evidence. No held claim was admitted or removed from a recall denominator. The alias candidates concern Itammar Steingberg/Steinberg, Ainur Zhaikan/Zhaikhan, and Jérémy Alain La Scala/La Scala-Jayet.

`proposal-validation.json` records the 45 source/quote/absence checks. `independent-review-template.json` freezes the proposed population by SHA-256 and draws 20 rows using a saved random seed. Its verdicts and reviewer fields are intentionally pending. The author has not provided independent approval.

The whole-census offline research inventory covers 174 native PIs, 2,841 known source URLs and 4,354 PI/source contexts; 1,559 URLs have saved bytes. This is a discovery inventory, with no prior whole-source receipts imported. Its pending cases are not 4,354 established omissions. The full board is in the shared scratch directory `epfl-stage06-20261219/research.json`; its compact summary is preserved here.

## Remaining work before EPFL can pass

1. Independently review the frozen first batch against the original captures and record every finding, including failed rounds.
2. Complete source research across the known census, retaining ambiguous affiliations, aliases, roles and dates as explicit holds. The sample-driven first batch does not certify school-wide completeness.
3. Consolidate approved evidence into one reviewed batch and build an isolated native candidate through the project closeout workflow. Check all appointment, identity, student and link dependencies.
4. Draw a new 30-PI recall sample after the final build, fill it by reading the saved member pages and obtain a fresh independent signoff. Perform the required seeded student audit on that final data.
5. Reevaluate stages 0–6 against the final package and confirm each has `gate=pass`, `open=0`, with no waived items. Refresh the school table from those results, then advance to CMU.

No canonical reviewed input, native package, recall record, table row or gate result was changed by preparing this report. The task remains EPFL-STAGE06-1219 on branch `agent/epfl-stage06-1219`.

# KAIST stage 2 — independently reviewed 2026-11-30

**Stage 2 passes the native gate with zero open findings and no waiver.** The final fixed 50-row exclusion audit was independently read by `review-kaist-stage2-1130`: 50 passes, zero failures, seed `kaist-stage2-20261130-r10`. All population fingerprints and the original seeded sample were preserved.

The source census retains all 777 discovery selectors with exactly one disposition each: 112 admitted faculty additions, 21 census aliases, and 644 explicitly unresolved exclusions. The unresolved decisions assert neither full-window faculty absence nor non-computing status. Native reconciliation produces 190 PI groups in the source-census preview. The existing scientific package still has 77 built PIs; this closeout preserves all scientific paper and student outputs. Downstream identity, home, period and paper work remains separate.

All 112 positive candidates and all 442 qualifying appointment observations were checked against original response/DOM bytes and literal source text. Six observations from two truncated gzip responses remain held rather than qualifying evidence. Prior source-supported roles, computing-scope facts and access limitations remain recorded. No nickname merges, stale DBLP identifier carry, global name aliases or scientific whole-author-cluster grants were introduced.

The source repairs include four additional faculty: Edward Choi, Juho Lee, Se-Young Yun, and Steven Euijong Whang. Their explicit professor cards establish observations in 2020/2021 only; retrieval in 2026 creates no additional appointment year. Whang's stated EE faculty role is preserved even though the cards were found on the GSAI directory. The same-source identity bridges for existing faculty retain distinct Min H. Kim and Min-Soo Kim. Code `69a23445` makes native census rebuilds honor their already reviewed identifier rejections.

## Independent review history

- R7 and its unjudged sample remain preserved in the earlier worker frame; no verdicts were carried forward.
- R8: the actual fixed review found 47 passes and three false exclusions. `STAGE-2-R8-FAILED-AUDIT.json` preserves those original judgments. All nine source-proven native/reviewed identifier-bridge cases in the full 668-row class were corrected before R9; the other 659 holds and the original 108 additions were unchanged.
- R9: the actual fresh review found 48 passes and two false exclusions for Yong Man Ro. `STAGE-2-R9-AUDIT-BEFORE-FIXES.json` preserves them. A complete exact-profile pattern review checked 366 DBLP, 261 OpenAlex and 32 official source-record selectors using the complete original discovery cache and 637 hash-verified response/DOM records. It found 15 false exclusions across ten faculty, including the four new admissions. All were repaired before R10; the other 644 holds and all original 108 positive decisions/additions remained unchanged.
- R10: only after the completed class repair, native checks, and positive-source verification, the final fixed 50 of 644 was drawn and actually reviewed. It passed 50/50.

The full-class receipts are `STAGE-2-R9-CLASS-REPAIR.json`, `STAGE-2-R9-IDENTITY-SOURCES.json`, `STAGE-2-R10-CLASS-REPAIR.json`, and `STAGE-2-R10-PROFILE-SOURCES.json`. Detailed original-byte and reviewer bindings are retained under `scratch/kaist-stage2-1130/rework-r10`. The canonical census installation uses a preimage-bound six-file promotion; `canonical-stage2-promotion.json` records native readback and preservation of the scientific package.

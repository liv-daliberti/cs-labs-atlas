# UIUC stage 2: faculty census

Completed 2026-11-28. **Gate 2: pass; 0 open items.** No waiver was used.

The initial gate had 614 findings from legacy unresolved candidate decisions and
source-identity collisions. The existing `excluded_audit.py convert` policy was
applied with each candidate source ID retained: 589 source-coverage exclusions
and 25 collision identities. These are unresolved exclusions, never proven
faculty absences. All 179 previously terminal decisions were preserved.

The fixed independent audit used seed `3c265e439be9` and the original 614-row
population. Reviewer `codex-uiuc-stage2-audit-20261128` checked all 50 sampled rows:
49 passed and one failed. The failure remains recorded as `fail`, `fixed: true`;
the draw, seed and population were not changed after review. The reviewer
verified 1,413 retained successful HTML bodies and all eleven original annual
appointment PDFs with zero hash mismatches.

The failed exclusion was Mikel Hernaez. His own CV states a UIUC Institute for
Genomic Biology research-director appointment in 2017–2019 and separately names
him as affiliate faculty. The grant-maker's original page explicitly names the
Hernaez lab and its lead investigator at UIUC. The existing computing-author
candidate is A5044149683: 22 school papers, 10 DBLP indexed (45.5%). He is now an
accepted historical research/affiliate PI with `own_group` basis and a reviewed
census addition. No ladder rank was inferred from the director title. The
explicit CV interval is retained at year precision; neither a 2020 annual
administrative row nor retrieval of an undated affiliate statement creates a
later faculty year or a 2026 appointment. Bibliographic anchoring remains stage 5.
The independent reviewer also verified the actual repair and the unchanged
fingerprints of the other 613 exclusions.

Final discovery decisions cover all 793 candidate identities: 161 accepted,
613 unresolved exclusions (588 source coverage; 25 identity collision),
11 research/other rank, 3 census aliases and 5 scope exclusions.

During verification the registered listing input directory was missing. The
retained input from `scratch/paper60-land-1123/canonical-roots/uiuc` was recovered:
262 faculty listing rows, their coverage/listing files and captured-source
SQLite store. Every row's literal quote and source hash was verified against
three original official directory bodies. The native census refresh retains
all 257 core faculty identities and the same 198 core PIs; previously reviewed
year proofs are replayed. The refreshed collection preserves every existing
person record and adds Hernaez. The standard archived-listing cross-check and
the supplementary 262-row live-listing consistency check found no missing names.
The chain coverage check has no unexplained items after installing its result.

There are now 175 reviewed PI additions. The native hierarchy still contains
370 PIs; integrating the new historical PI into native lab/student/paper outputs
belongs to the stage-3 rebuild. This stage does not certify exhaustive historical
coverage. The separate 30-case historical name/PI-basis follow-up remains on
`UIUC-CENSUS-RECONCILE-1123`. Later protocol stages remain open.

Evidence is in `reviewed/excluded-unresolved-audit.json` and
`reviewed/excluded-converted-ledger.json`; the admission is replayable from
`cs-related-hand.json`, `pi-basis-evidence.json`, `census-additions.json` and
`census-overrides-school.json`. Original bodies are retained in UIUC's source
store. Detailed recovery, source-import, independent review and repair receipts
are in `scratch/uiuc-stage2-20261128/` and the local stage report directory.

Validation: existing historical-appointment and PI-basis validators pass;
charters and lint pass. Full repository landing checks are recorded in the task
landing log. The progress table refresh changes UIUC stage 2 only and recomputes
the existing score/rank; other measurements retain their original timestamps.

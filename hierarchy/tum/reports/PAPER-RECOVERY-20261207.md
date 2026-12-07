TUM paper recovery, 7 December 2026
==================================

The native dataset now contains papers for 164 of 168 faculty labs (97.6%), compared with 3 of 168 (1.8%) in the selected progress-table row. All 168 original PI names and all 380 original paper source identifiers remain. There are 11,491 PI–paper entries representing 10,948 distinct native work identifiers, compared with 380 entries before recovery. These are paper coverage counts, not a claim of complete bibliographies or member/student coverage.

The missing DBLP person extraction was restored, existing accepted OpenAlex identities were wired into native attribution, and source-backed faculty name variants, identifiers and appointment periods were added. Exact owned citations supply per-work identity for six PIs; every one of the 321 retained citations passed SHA-256 and literal source-quote replay. Normal identity, TUM affiliation, appointment-window and publication-type checks remain in force.

Four original full-text/publisher records were recovered separately: Johann Schlichter's 2016 CoRR preprint; Anthony Lin's author-posted SETTA2026 conference edition; Velvet Spors's 2026 journal article; and Alexandros Hollender's November 2026 preprint. Lin's conference edition explicitly lists TUM; the earlier 2025 arXiv first version was not used to establish a 2026 affiliation. The primary records retain complete bylines and original source hashes.

Claudia Plant's exact curated DBLP person was accepted with institutional corroboration; both inconsistent ORCIDs on that record were excluded. Paulson's own homepage verifies his identifiers, but the apparent 2018 Sledgehammer paper is explicitly rejected: the original publisher dates it May 15, 2012, outside the 2016–2026 window.

The accompanying `lab-paper-coverage-20261207.csv` lists all 168 labs, before/after paper counts and a source identifier for one example paper per covered lab.

Four labs remain unresolved: August-Wilhelm Scheer, Lawrence C. Paulson, Markus Götz and Sebastian Werner. The accompanying gap inventory records the sources and reasons. Recent original Götz and Werner bylines checked credit KIT or TU Berlin; coauthors' TUM affiliations and current TUM lab listings were not substituted for their own paper affiliations. These are unresolved searches, not no-paper exemptions or proof that qualifying papers cannot exist.

Validation and integration
--------------------------

Slurm job 32771620 rebuilt the complete native package from pinned commit 8be614b5e48b8b764229d05e7c926b88840e97d0 in an explicitly routed private overlay. Native schema validation checked 16 files with 0 violations; 16 optional files were absent. Independent recount confirmed the exact 168-name census, 164 labs with papers, 11,491 entries and the four expected gaps. The five native package files were promoted byte-for-byte after validation, with the prior canonical package backed up. The measurement JSON records SHA-256 hashes for all tracked TUM reviewed inputs and all five package outputs and the original build provenance is retained unchanged.

Durable raw evidence: `/n/fs/resemble/homogenizing-science/schools/tum/raw/paper-recovery-20261207/`.
Build logs, validation, baseline and pre-promotion backups: `/n/fs/resemble/homogenizing-science/scratch/tum-papers-20261207/`.
Reviewed additions: `census-overrides-school.json`, `pi-publication-lists.json`, `publisher-publications.json`, `paper-recovery-review.json` and `paper-claim-review.json` in `hierarchy/tum/reviewed/`.

Rebuilding the recovered inputs
-------------------------------

`tools/paper_recoveries.py tum` validates immutable source bytes and materializes the reviewed Schlichter record into the existing DBLP recovery format. Lin's complete labpage recovery record is preserved in `pi-publication-lists.json` under `Anthony Lin[0].recovery`; materialize that row into the existing `labpage-recovered.jsonl.gz`, preserving other `(pi,key)` rows, before rebuilding. Both materialized inputs are already present in canonical TUM work data. These are reviewed original-source recoveries, not claims that an automated collector admitted them.

The TUM-only progress refresh reads the promoted native package and asserts that every other school's recorded onboarding observation is unchanged. No release, publication-copy retrieval, website deployment or student recovery is included in this task.

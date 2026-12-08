# Penn and UC Irvine full lab bibliographies

## Final bounded recovery checkpoint

Both final native trials passed schema validation on six available files with zero violations, and original-link conservation has zero unexplained losses. Every integrated author ID and both source-backed DBLP spelling variants were verified in the actual final native PI records. All final native/source files are frozen with hashes under `scratch/penn-uci-papers-20261208/final-frames/`.

| School | Baseline links | Final lab–paper links | Unique papers | Labs with papers | Full DBLP lab inventories |
|---|---:|---:|---:|---:|---:|
| Penn | 123 | 7,021 | 6,092 | 145/156 | 109 |
| UC Irvine | 0 | 10,451 | 9,381 | 220/241 | 155 |

[Final Penn per-lab inventory](upenn-final-labs.csv) · [summary](upenn-final-summary.json) · [schema](upenn-final-validation.json) · [conservation](upenn-final-conservation.json). [Final Irvine per-lab inventory](uci-final-labs.csv) · [summary](uci-final-summary.json) · [schema](uci-final-validation.json) · [conservation](uci-final-conservation.json).

These are provisional bibliography inventories, not canonical research packages or complete lab bibliographies. Penn retains 2,537 unmatched DBLP candidates and Irvine 2,671; appointment, affiliation, publication type and identity review determine which are eligible school papers. Independent review `PENN-UCI-IDENTITY-REVIEW-1208` remains open. No new blanket `no_identity` or `no_papers` claims were added.

The chronological checkpoints below retain the exact first measurements, failures and restarts. The author review ledger required a separate native integration step: `32783924` attached captured school-work evidence and source spelling aliases to the actual native override layer, preserving existing decisions and holds. The final rebuild was gated on that step as well as the completed publication-page and exact-DOI recovery arrays. Local author-snapshot coverage was limited: six of 196 Penn IDs supplied 878 works, and two of 237 Irvine IDs supplied 215 works. This was recorded as limited coverage rather than a complete author search. All bounded source stages completed; source suggestions were not promoted by job success or schema validation.

The owner requested recovering as many eligible papers as possible for every lab, following the Nanjing/Waterloo checkpoint pushed to `dev` at `cfa20c58c` on December 8, 2026. The study window is 2016–2026. A lab with one paper is not considered complete.

| Baseline | Lab records | Labs with papers | Lab–paper links |
|---|---:|---:|---:|
| Penn | 156 | 4 | 123 |
| UC Irvine | 241 | 0 | 0 |

At baseline both schools had complete recorded institution sweeps and lacked a school-specific full DBLP person extraction. The private pass collects complete DBLP bibliographies and page metadata, checks saved primary-page identity links, proposes remaining author identities, recovers exact bibliography gaps and compares each lab against its full reference inventory. School affiliation, appointment, publication type and edition rules still apply. Identity proposals and publication-page suggestions require source review; no lab is declared complete from coverage counts.

Run directory: `/n/fs/resemble/homogenizing-science/scratch/penn-uci-papers-20261208`. `INPUTS.json` binds the exact initial inputs. Each school has its own private overlay; reviewed decisions and mutable capture databases are materialized before collection. Canonical packages and other workers' source files remain outside this private trial. Raw bibliographies and databases stay on disk under the existing data policy.

## Collected reference inventories

| School | Extracted candidate persons | Selected IDs found | Publication records, all years | Records with page ranges |
|---|---:|---:|---:|---:|
| Penn | 386 | 110/110 | 24,541 | 17,097 |
| UC Irvine | 608 | 154/154 | 33,594 | 25,621 |

Reference totals include unresolved candidates and are not admitted school papers. The production census/index passes on all 228 effective Penn input rows and 389 Irvine input rows, preserving 156 and 241 native labs respectively. Collection array `32783158` is pinned to `3cda6a2ae`; the capture-only prefetch `32783254` completed using existing saved discovery records. `PIPELINE.json` in the run directory records restart status and follow-up stages.

## Source safeguards

The saved Irvine GitHub lab page linked a student ORCID inside the exact table cell **Haoyu Wang PhD Student**. The private override excludes that ORCID from A. Lee Swindlehurst; his separate retained ORCID remains present in the rebuilt census. [Exact source evidence and private amendment](own-decisions/uci-swindlehurst-student-orcid-exclusion.json).

The stock automatic author proposals were inspected for raw names, publication years, ORCIDs and venues: [128 selected Penn proposals](own-decisions/upenn-auto-selection.json) and [200 selected Irvine proposals](own-decisions/uci-auto-selection.json). Application follows the stable first build and preserves every prior reviewed decision and identity hold. Two Irvine clusters are deferred: John L. Crawford has a dance/informatics faculty record while the proposed cluster contains only 2025 neurosurgery records; Jing Zhang retains the primary ORCID but the proposed cluster needs per-work review across sleep and computing venues. These deferrals are not claims of zero papers or exhausted research. Ambiguous and unmatched author candidates remain open.

Independent source review is tracked as `PENN-UCI-IDENTITY-REVIEW-1208`. No source worker certifies this trial as independently audited or canonically promoted.

## Validated first native trials

| School | Lab–paper links | Unique papers | Labs with papers | Native schema violations | Original links retained |
|---|---:|---:|---:|---:|---:|
| Penn | 6,093 | 5,266 | 107/156 | 0 | 123/123 |
| UC Irvine | 8,376 | 7,483 | 156/241 | 0 | 0/0 |

Each schema checked six available native files. Five optional downstream files are absent. All original links were compared by exact DOI/OpenAlex/work identifiers including retained editions; no unexplained losses occurred. [Penn inventory](upenn-first-labs.csv) · [Irvine inventory](uci-first-labs.csv) · [Penn conservation](upenn-first-conservation.json) · [Irvine conservation](uci-first-conservation.json). These are provisional inventories, not independently audited canonical packages.

Two further bibliography bindings are supported by prior positive ORCIDs, the official DBLP person records and their matching school homepage URLs: [Stephan/Steve Zdancewic at Penn](own-decisions/upenn-source-bibliography-binding.json) and [Sandra/Sandy Irani at Irvine](own-decisions/uci-source-bibliography-binding.json). Both full publication lists were already extracted. The complete production identity graph still passes without changing lab membership. No blocked school page was fetched; the DBLP source metadata was read independently. These additions feed the next native trial and are not counted in the first table.

## Continuing recovery jobs

Array index 0 is Penn and index 1 is Irvine. Extension `32783622` freezes the existing native frame, preserves all existing reviewed author decisions and holds, applies the hash-bound inspected automatic selections and rebuilds the native identities before gathering local author-snapshot works. Publication-page recovery `32783647` and exact DBLP gap recovery `32783648` follow it. Final native rebuild, schema, exact conservation and immutable review frames run in `32783652` after both recovery arrays finish, including bounded partial outcomes. Follow-up jobs are pinned to `f1296c772`.

The cluster was fully allocated when the follow-up stages were queued; the scheduler could not forecast a free allocation in the dependent dry-run. The same 32 GiB/two-CPU configuration had already completed both collection trials. Jobs remain in the normal queue with explicit dependencies. Inspect `squeue`, `sacct`, `PIPELINE.json` and the actual stage logs before restarting anything; do not duplicate an active stage or treat job completion as independent source certification. Exact final counts remain pending those stages.

### Checkpoint restart

Extension `32783622[0-1]` stopped before applying any author selections because the checkpoint list included an unregistered data filename. Both failures and their logs remain preserved. The corrected helper `b7dee219b` was exercised against both real private overlays and froze 23 files per school. The first paper outputs were untouched. Replacement extension `32783742[0-1]` uses the corrected code; pending page/recovery arrays were reattached to it. Old pending finalizer `32783652` was cancelled and replaced by `32783744[0-1]`, also pinned to the corrected code, after the same two recovery arrays. These newer identifiers supersede the earlier continuation description; the run's `PIPELINE.json` retains all versions and failure history.

# Penn and UC Irvine full lab bibliographies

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

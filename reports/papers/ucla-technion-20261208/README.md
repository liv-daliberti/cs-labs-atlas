# UCLA and Technion full lab bibliographies

The owner requested this pass after pushing Penn/Irvine to `dev` at `0a9d8aa59`. The window is 2016–2026. The objective is full eligible bibliographies for every lab; a nonempty lab is not certified complete.

| Baseline | Lab records | Labs with papers | Lab–paper links |
|---|---:|---:|---:|
| UCLA | 180 | 2 | 21 |
| Technion | 159 | 3 | 49 |

Both recorded institution sweeps pass for all eleven years: UCLA 223,218 works and Technion 46,714. Both lack a school-specific full DBLP extraction at baseline. The private pass collects complete DBLP publication lists and page metadata, reviews primary profile identifiers, inspects automatic author proposals, integrates selected identities with captured school-work evidence into the native override layer, and validates actual native uptake. It then checks source publication pages and exact bibliography gaps before the final native schema, original-link conservation and per-lab inventory.

All data mutations occur in private overlays under `/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208`. Reviewed files and mutable capture databases are materialized before collection. `INPUTS.json` binds the original inputs; `PIPELINE.json` records code pins, jobs, failures and restarts. Raw bibliography extractions and native packages stay on disk under the existing data policy. Independent source review and canonical promotion are separate from these provisional recovery inventories. Existing positive decisions and identity holds are preserved; no blanket no-paper or no-identity claims are added to close gaps.

The validated first native frames contain **8,243 UCLA lab–paper links (7,559 unique works; 165/180 labs nonempty)** and **4,327 Technion links (4,033 unique works; 150/159 labs nonempty)**. Each school passes all six available schema checks with zero violations; five optional downstream files are absent. All 21 UCLA and 49 Technion original links are retained. Full DBLP records are present for 130 UCLA and 133 Technion native labs. These are first-frame results, before the final source recovery pass.

The full selected-author fallback completed every query batch (UCLA 11/11; Technion 7/7; 165 API calls total), recording 19,167 and 9,888 distinct source works respectively. Existing native snapshot bodies remain unchanged; only records created on or before 2026-10-14 fill the native cache. The 358/236 distinct newer records are retained separately for per-work review. Fifteen exact owned-bibliography cases were individually inspected against author identity, literal school affiliation and captured faculty-year evidence, and receive provisional producer per-work decisions. Source candidates are not all lab papers.

Primary-page and exact DBLP gap recovery remain active. The final job waits for both source writers, keeps known unreviewed newer-index recoveries as proposals, then runs a stable native rebuild, actual identity checks, schemas, original-link conservation and an immutable final frame. No independent source certification or canonical promotion is claimed.

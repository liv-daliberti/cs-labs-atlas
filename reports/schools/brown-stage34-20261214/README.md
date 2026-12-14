# Brown University — Stages 3–4, 2026-12-14

Brown’s live Stage 3 already passed when this task began; the selected easy-wins table still showed 26 older findings. The eight remaining Stage 4 gap years are now directly evidenced, with no open Stage 3 or Stage 4 item in the reviewed native build.

| Measure | Before | After |
|---|---:|---:|
| PI labs | 98 | 98 |
| Live Stage 3 open items | 0 | 0 |
| Live Stage 4 open items | 8 | 0 |
| Distinct attributed works | 118 | 118 |
| Lab–paper links | 118 | 118 |
| Labs with attributed papers | 3 | 3 |

[Paper index for all 98 labs](papers-by-lab.md) · [CSV with identity and appointment evidence](papers-by-lab.csv).

**Coverage remains unresolved.** Ninety-five labs have no attributed papers in the current build. They remain visible in the index with an explicit unresolved-coverage statement. The unchanged 118-paper package is not a complete Brown bibliography. The live Stage 5 gate still has 188 identity/yield findings; neither identity holds nor paper completeness are waived by passing Stages 3–4. No identity anchor is invented to increase the paper count.

## What changed

Only the eight required appointment gaps are added: Björn Sandstede, 2018; Bertram F. Malle, Hamish S. F. Fraser, Steven A. Sloman, William H. Warren, Wilson Truccolo, Roberto Serrano, and Joseph H. Silverman, 2020. Their `year_proofs` feed the native builder, and matching `gap_year_evidence` entries feed Stage 4. The existing census boundaries and admissions are preserved.

The evidence comprises two owned CVs, two explicit professorial career statements, three dated Brown pages, and one exact NIH application record. [Appointment decisions](appointment-decisions.json), [original-source replay](source-review.json), and [native proof readback](native-year-proof-check.json) preserve the exact URLs, original SHA-256 values, literal excerpts, capture dates and qualifications. The two CV first pages were visually checked. Warren’s document date comes from the original PDF title/creation metadata, rather than dates in its bibliography. Sandstede’s 2022 rank transition is not treated as a departure.

NIH application 9919647 names Truccolo as Associate Professor (Tenured) at Brown in fiscal year 2020, with award notice March 12, 2020. It is retrieved through the documented public API: the exact POST request body, request hash, and original response are retained together. The project duration does not become an appointment span. The website’s robots endpoint returned HTML instead of usable robots rules and was declined; the separate API returned robots HTTP 404, which native policy accepts as no robots rules. [Policy outcomes](capture-policy-outcomes.json) retain this distinction. No website workaround was attempted.

Existing Stage 2/3 audit populations are unchanged. The homes and websites audits retain their original independent reviewers and historical corrected failures. This task does not redraw, rewrite or impersonate those reviews.

## Verification and reproduction

The native private rebuild used source commit `cc33657b7d84be27ab9608903a0efb9e6af3869c`, Slurm job `32898466`, 3 CPUs, 40 GB, a 45-minute limit, and successful submission preflight. It completed in 4:01 with exit 0.

All 118 original `(PI, OpenAlex ID)` records remain selected, with no dropped lab, lost paper, edition remapping, or new paper; the scientific gzip bytes are unchanged. The eight new historical year proofs all occur in the corresponding native PI listings. See [conservation](paper-conservation.json), [inventory manifest](inventory-manifest.json), and [live gates and source checks](gate-and-source-checks.json).

`review_sources.py` verifies original HTML, PDF and structured API responses against the unrevised preimage and records the reviewed decisions. `retain_sources.py` appends accepted originals to the canonical cache, refusing to replace a conflicting URL/hash; it backs up the canonical DB first. `check_gates.py`, `reconcile_papers.py` and `export_inventory.py` can replay the evidence, gates, original-ID conservation and exports using the selected `atlas_paths` environment. `baseline-bundle-receipt.json` pins the original package and local backups.

The reviewed inputs and inventory are prepared and verified privately before landing. Final canonical rebuild, fresh Stage 3/4 receipts and export equivalence checks are retained under `scratch/brown-s34-20261214/`. Source full texts, CV pages and the full NIH response are kept in capture stores, not copied into the public report.

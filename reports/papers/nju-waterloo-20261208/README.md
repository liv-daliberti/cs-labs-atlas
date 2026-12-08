# Nanjing and Waterloo full bibliography recovery

## Final recovery checkpoint, December 8

All bounded collection stages have finished. Final native trials have **6,769 lab–paper links at Nanjing** (5,396 unique papers; 123/344 provisional lab records with papers) and **9,511 at Waterloo** (8,636 unique papers; 289/305 labs with papers). The later author, publication-page and exact-DBLP recovery added 339 and 525 links respectively beyond the source checkpoints below. Both schemas have zero violations across six available native files. Every original link was checked again: 1,108/1,110 retained at Nanjing and 296/300 at Waterloo, with the same six documented exclusions and zero unexplained losses.

These are provisional bibliography inventories. Nanjing retains 4,464 unmatched DBLP candidates (309 with supported appointment years); Waterloo retains 5,772 (1,096 with supported appointment years). Candidate counts include papers that may fail school affiliation, type or version rules. Independent identity review and canonical promotion remain open; no lab is certified complete. Raw/native frames are frozen at `scratch/nju-waterloo-papers-20261208/final-frames/`. The chronological earlier checkpoints below are retained for provenance.

| Final receipts | Nanjing | Waterloo |
|---|---|---|
| Per-lab inventory | [CSV](nju-final-labs.csv) | [CSV](uwaterloo-final-labs.csv) |
| Summary and hashes | [JSON](nju-final-summary.json) | [JSON](uwaterloo-final-summary.json) |
| Original-paper conservation | [JSON](nju-final-conservation.json) | [JSON](uwaterloo-final-conservation.json) |
| Schema validation | [JSON](nju-final-validation.json) | [JSON](uwaterloo-final-validation.json) |

The target is as much of each admitted lab's 2016–2026 bibliography as the sources support. Giving a lab one paper does not establish publication completeness. Publication metadata recovery and acquisition of PDF copies are separate measurements.


**Measured private checkpoints:**

| School | Lab–paper links before | Links now | Unique papers now | Labs with papers now |
| --- | ---: | ---: | ---: | ---: |
| Nanjing | 1,110 | 6,430 | 5,163 | 120/344 provisional records |
| Waterloo | 300 | 8,986 | 8,158 | 289/305 |

Both native schema checks pass with zero violations and both original-paper conservation checks have zero unexplained losses. Nanjing's denominator includes the approved duplicate-name cleanup and is not certified as distinct people. These trial inventories have not replaced canonical packages or the progress table. Further collection continues. [Machine-readable checkpoint](campaign-state.json).

## Starting point

| School | Canonical lab records | Labs with papers | Lab–paper links | Unique papers |
| --- | ---: | ---: | ---: | ---: |
| Nanjing | 532 | 23 | 1,110 | 1,070 |
| Waterloo | 305 | 8 | 300 | 300 |

These observations were made December 8, 2026. Nanjing's 532 records predate the duplicate-name merge authorized in D-0127; they are not 532 certified distinct people. The canonical Waterloo package includes the latest Stage 3 changes. Both canonical school institution sweeps are complete for their recorded snapshot: Nanjing 142,259 works; Waterloo 72,064. A complete institution sweep is not a complete lab bibliography.

The local full school-specific DBLP persons extractions were missing for both schools. Recovery uses the official DBLP bulk dump, existing source-owned identifiers, saved PI pages, and the institution sweeps. Existing positive identity bindings are retained. New name-derived matches remain subject to the identity audit; no Stage 5 pass or bibliography-completeness certificate is asserted.

## Run and evidence

Task: `NJU-WATERLOO-PAPERS-1208`. Private run directory: `/n/fs/resemble/homogenizing-science/scratch/nju-waterloo-papers-20261208`.

`INPUTS.json` records the private input hashes. `baseline/*-summary.json` bind the original measurements. The first restartable Slurm collection job is `32781025`, pinned to code `b2dbe99690450c621a91dbc0faed9f512234ceea`. The collection retains prior positive DBLP decisions, runs the standard DBLP resolution and school-specific full bibliography extraction, collects page ranges, proposes OpenAlex identities, and builds a trial native package. Nanjing's private census inputs include the source worker's D-0127 merge; that source change is not promoted by this collection task.

## Per-lab comparison

`audit.py` reads the routed native paper inventory and full DBLP persons file. It produces one row for every lab, plus exact missing-record candidates and source hashes. DBLP records are compared by DOI or normalized title; CoRR preprints are counted separately. Unmatched published records are separated by whether the native appointment evidence supports their year. They are candidates for research, not automatically missing school papers: affiliation, identity, research type and version deduplication still need checking. Labs outside DBLP need primary publication lists and other scholarly sources.

```sh
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" audit.py uwaterloo --out /path/to/report
```

The next work is to reconcile all supported source bibliographies against the trial inventory, research ambiguous identities and appointment gaps, and recover source-confirmed papers missing from the indexes. Shared census, homes, websites and the progress table remain with their current owners while these private trials run.

## First measured Waterloo trial

The December 8 private automated trial preserves all 305 lab records and has 8,979 lab–paper links, 8,152 unique papers, and 288 labs with papers (from 300 links, 300 unique papers and eight labs). These results have not been promoted to the canonical package or progress table, and the new identities have no independent Stage 5 audit certificate.

The full DBLP source holds 875 person records and 47,566 publication records; 220 admitted labs have a full extracted DBLP list. The report identifies 1,621 unmatched publication records with a supported appointment year and 4,682 with an unresolved/outside appointment year. These are bibliography candidates, not automatically research papers missing from Waterloo.

All 296 still-qualifying original links are retained. Four original records are set aside with explicit source-backed explanations: a 2015 venue version outside the window; a one-page tutorial abstract; a 2017 venue version whose appointment year remains unproven; and a three-page magazine column. There are no unexplained original-link losses. Native schema validation checked six available files with zero violations; five optional downstream files are absent.

Evidence: [per-lab CSV](uwaterloo-trial-labs.csv), [summary and source hashes](uwaterloo-trial-summary.json), [original-paper conservation](uwaterloo-trial-conservation.json), [schema validation](uwaterloo-trial-validation.json). The immutable native frame and full bibliography remain in the run's `identity-trial/` directory. The 67 added automatic OpenAlex proposals and all original identity holds are retained in the private run; automatic proposals are not presented as an independent human source audit.

## Primary-source Waterloo follow-up

The later source trial has **8,986 lab–paper links, 8,158 unique papers, and 289/305 labs with papers**. Gregor Richards's named official Cheriton profile explicitly links the exact DBLP PID; its original bytes and literal link were checked. Sibel Alumur Alev's official profile explicitly dates joining Waterloo to 2014. That appointment evidence was added, while the existing explicit identity hold still prevents attributing papers to her without separate ownership evidence.

The original-paper conservation check still retains 296 exact links and explains the same four exclusions, with no unexplained losses. The later native schema validation also has zero violations. [Current per-lab CSV](uwaterloo-source-labs.csv) · [source-trial summary](uwaterloo-source-summary.json) · [conservation](uwaterloo-source-conservation.json) · [validation](uwaterloo-source-validation.json).

## Nanjing identity safety and continuation

The full Nanjing extraction retains 2,024 DBLP person records, 65,597 publication records and 52,395 page-range records, including all 131 selected person IDs. New automated bindings exposed 37 overlapping source-identity groups. Sixty-seven new assignments are deferred; all 27 original positive DBLP decisions remain exact. This is an open co-reference research class, not evidence of zero publications or exhausted identity research. No identifier-forced English/Chinese census merge was made.

Two already-reviewed additions with the same Chinese names as core census records were aligned under the owner's D-0127 rule. Every previous field and collection person identifier was preserved. The complete production census/index stage now passes on 577 effective input rows and 344 native lab records; these remain provisional source counts rather than certified distinct people. [Census/index validation receipt](nju-census-validation.json).

The original failed build logs and all collected sources remain available. The native-only restart is `32782236`. Its successful completion enables author-snapshot collection (`32781369`), followed by publication-page discovery (`32781376[0-1]`) and exact missing-DBLP-paper recovery (`32781440[0-1]`). Final trial inventories and schema checks run in `32781556` after both recovery arrays. `PIPELINE.json` in the run directory is the authoritative restart map. Do not resubmit an active stage. Source/page proposals do not establish acceptance or independent audit clearance.

## Completed Nanjing native checkpoint

Native-only restart `32782236` completed successfully. The measured trial contains **6,430 lab–paper links, 5,163 unique papers, and 120/344 provisional lab records with papers**. Of the original 1,110 links, 1,108 are retained after the owner-approved name mapping. The two excluded items have explicit metadata explanations: the journal version of C3D+P is dated 2015, before the study window; the GECCO item is a two-page single-author invited abstract under the existing rule. There are zero unexplained original-link losses. Schema validation checked six available native files with zero violations; five optional downstream files are absent.

The comparison identifies 653 unmatched DBLP publication records with a supported appointment year and 4,157 with an unresolved/outside appointment year. These are research candidates, not automatically missing Nanjing papers. Two hundred twelve provisional lab records still need an author identity; unresolved English/Chinese co-reference remains part of that research queue.

[Per-lab CSV](nju-trial-labs.csv) · [summary and source hashes](nju-trial-summary.json) · [original-paper conservation](nju-trial-conservation.json) · [schema validation](nju-trial-validation.json). The complete measured frame is retained in the private run's `identity-trial/` directory. The subsequent author-snapshot extension is running; its limited author-index coverage is recorded rather than treated as a complete search. Publication-page and exact missing-paper recovery follow it automatically. Accepted output still requires source review and the independent audit; no school or lab is declared bibliography-complete.

## Owner-authorized dev checkpoint

The owner explicitly requested pushing this recovery checkpoint to `dev` on December 8, 2026. The [own-decision packet](own-decisions/MANIFEST.json) retains this worker's automatic proposals, source-backed amendments, conservative deferrals and exact same-name source alignment. These files are review inputs and do not approve the identities. Other workers' uncommitted source files are not included. Raw bibliography extractions, native packages and capture databases remain in their routed on-disk locations under the existing data policy. Canonical promotion and research-release certification remain separate from this dev checkpoint.

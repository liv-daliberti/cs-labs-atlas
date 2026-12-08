# Nanjing and Waterloo full bibliography recovery

The target is as much of each admitted lab's 2016–2026 bibliography as the sources support. Giving a lab one paper does not establish publication completeness. Publication metadata recovery and acquisition of PDF copies are separate measurements.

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

## Measured Waterloo trial

The December 8 private automated trial preserves all 305 lab records and has 8,979 lab–paper links, 8,152 unique papers, and 288 labs with papers (from 300 links, 300 unique papers and eight labs). These results have not been promoted to the canonical package or progress table, and the new identities have no independent Stage 5 audit certificate.

The full DBLP source holds 875 person records and 47,566 publication records; 220 admitted labs have a full extracted DBLP list. The report identifies 1,621 unmatched publication records with a supported appointment year and 4,682 with an unresolved/outside appointment year. These are bibliography candidates, not automatically research papers missing from Waterloo.

All 296 still-qualifying original links are retained. Four original records are set aside with explicit source-backed explanations: a 2015 venue version outside the window; a one-page tutorial abstract; a 2017 venue version whose appointment year remains unproven; and a three-page magazine column. There are no unexplained original-link losses. Native schema validation checked six available files with zero violations; five optional downstream files are absent.

Evidence: [per-lab CSV](uwaterloo-trial-labs.csv), [summary and source hashes](uwaterloo-trial-summary.json), [original-paper conservation](uwaterloo-trial-conservation.json), [schema validation](uwaterloo-trial-validation.json). The immutable native frame and full bibliography remain in the run's `identity-trial/` directory. The 67 added automatic OpenAlex proposals and all original identity holds are retained in the private run; automatic proposals are not presented as an independent human source audit.

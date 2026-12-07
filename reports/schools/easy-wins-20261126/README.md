# Current all-school progress — December 6, 2026

All 40 schools have fresh measurements of their current canonical native packages, live gate findings and exact-inventory local-copy counts. Each row retains its actual observation time and pinned measurement-code revision. Scores use the existing formula and are reranked from these measured facts. The current receipt identifies working-tree evidence versions, including pending source edits, without treating the refresh as approval of those edits.

**Stages 0–5: 32/40 original schools pass every gate.** All 40 pass gates 0–4. PKU is newly delivered; exact outstanding cases are in [NEXT-WINS.md](NEXT-WINS.md).

[Full 40-school table](table.md) · [CSV](table.csv) · [Easiest next wins](NEXT-WINS.md) · [Machine-readable snapshot](snapshot-ranked.json) · [Yesterday's local acquisitions](YESTERDAY-LOCAL.md)

The table also monitors **Stage 11: paper code discovery** using separate
searched-paper and code-found counts for every university. Per-lab and per-paper
reports live in each school's routed reports directory. See
[the collection workflow](../../../docs/PAPER-CODE.md) for research and recording
commands. Refresh the baseline with `atlas paper-code status all --write` (or
submit `paper-code.slurm` with the existing snapshot environment), then rerun
`render.py` with `PYTHONPATH="$PWD/tools"`. No repository is counted as found
until its exact paper association has captured evidence. These observations
retain their own timestamps and do not change existing scores.

**November 29 local acquisitions: 973 distinct qualifying catalog papers, including 972 in the current lab inventories.** The calendar day uses America/New_York, from November 29 05:00 UTC through, but excluding, November 30 05:00 UTC. Exact original hashes, native work identity and DOI deduplicate acquisitions across schools. Of the 972 lab papers, 808 have remote-source acquisition provenance and 164 have only recorded local-file import provenance. This counts retained qualifying acquisitions, not HTTP requests or a reconstructed net library-stock change. The linked acquisition report gives the school breakdown and evidence and preserves its original inventory baseline and measurement window.

## Measurement and interpretation

Scores retain the formula: 30% student coverage, 20% PI-paper coverage, 20% resolved homes/websites, 20% gates and 10% qualifying local-copy coverage. Copy recounts use the exact current native paper inventory and PDF quality rules version 2. Reviewed slide decks do not count as local research papers. A changed scope, identity, paper assignment or copy-quality decision can change a denominator or count without a new download.

The home/website column measures resolved process outcomes, including supported bounded reasons and official links that could not be fetched under the recorded access policy. It does not mean every PI has a working lab website. A prospective process inventory can differ from the built PI census; the table preserves those distinct denominators. An explicitly unproven appointment year remains unproven even when the relevant workflow gate passes.

The Live column retains the independently observed provisional website-publication baseline in website-publication.json. It is not a fresh deployment check or a formal research-release approval. The December 1 update reconciles these measurements with the latest website publication; it does not approve uncommitted research decisions or declare the formal research release complete.

`refresh.py` and `render.py` preserve the table recipe. `LATEST-REFRESH-EVIDENCE-20261206.json` binds all 40 December 6 observations, the execution helpers, isolated copy counters and input-version checks. Actively collected KAIST and UIUC capture databases are read from consistent SQLite backups; the live collectors and catalogs remain unchanged. Accuracy summaries are read from canonical live data, including retained local review rounds. Each row guards declared native and reviewed inputs, its accuracy summaries and package files; all sources are rechecked before rendering. Recent exact-inventory counters from this refresh may be reused with their original `counted_at` retained. Earlier all-school evidence and `STAGE-WRAP-EVIDENCE-20261130.json` remain historical records of their own measurements. Original catalogs, shared counters, school decisions and scientific outputs are preserved.

## Historical completed November 26 batch

The following results describe the original ten-task batch, rather than the current unfinished queue. Their original evidence and preservation receipts remain available.

| Order | Original win | Completed result |
| --- | --- | --- |
| 1 | Harvard schema repair | Normalized seven reviewed home-decision records without changing academic-home facts; all previously throwing gates now evaluate. |
| 2 | Seven offline availability ledgers | Created missing ledgers for UMD, ETH Zurich, Cornell, KAIST, NYU, UCSD and Northeastern; all seven passed gate 8 at initial validation. Existing local-copy counters were preserved. |
| 3 | Toronto homes and websites audit | Corrected 39 academic-home decisions. Fresh independent homes draw passed 50/50; website draw passed 50/50 with six original positive-body retention limits disclosed. Gate 3 passes. |
| 4 | NYU excluded-faculty rework | Reviewed the full 358-row original excluded class and recovered 19 faculty. Fresh 50-row draw retained 49 passes and one source-backed fixed finding. Native census 208 to 227; PI-paper records 6065 to 6217. Gate 2 passes. |
| 5 | NTU, VT and WashU appointment gaps | VT official rendered profile supplies actual assistant/associate appointment dates. WashU 2024 and 2025 official programs recover 12 PI-paper records. NTU 2023–2025 remain explicitly unproven. All three gate 4 checks pass. |
| 6 | Oxford and UW paper gaps | Recovered 17 Oxford Rui Ponte Costa PI-paper records and one UW Andres Erbsen paper using retained primary evidence. UW now has papers for all 229 native PIs. Both gate 5 checks pass. |
| 7 | UIUC cached websites | Materialized the full 370-row register: 205 sites, 148 bounded reasons and 17 pending rows. Independent 50-row draw has 49 passes and one corrected foreign-profile finding. Sixteen official-link gaps remain. |
| 8 | Purdue cached websites | Expanded the register from 84 to 361 rows. Final: 161 sites, 153 bounded reasons, 47 pending; 59 prior cached rows corrected through class rework and independent redraw. Fresh draw retained 48 passes and two verified fixes. Fifty-two official-link gaps remain. |
| 9 | UMD researched student batch | Added 46 source-reviewed memberships across ten previously empty PI labs, with all 46 independently checked. Native builder added 191 student-paper links and preserved all 4873 PI-paper records. |
| 10 | NUS researched student batch | Added 43 source-reviewed memberships across ten previously empty PI labs, with all 43 independently checked. Native builder added 89 student-paper links and preserved all 6746 PI-paper records. |

## Historical November 26 validation and interpretation

The source landing passed 6,192 tests, with 23 skipped; lint and all 40 charter checks passed. Seven rebuilt native packages passed schema validation. Preservation receipts cover existing faculty, memberships and PI-paper records; UW has exactly three independently source-checked visiting-scholar candidate links retired by the current student-role guard. The memberships and all corresponding papers remain.

This batch added 19 faculty, 182 PI-paper records, 89 student memberships across 20 previously empty labs, and 280 derived student-paper links. PI-paper records count PI/work relationships and can overlap across labs. The independently reviewed new facts concern source-backed memberships; the 280 generated links have native preservation checks and were not each hand-certified.

NTU’s 2023–2025 appointment years remain unproven. At that November 26 checkpoint, UIUC and Purdue retained pending websites and provenance/audit work. Toronto’s initial website audit records six cases whose original positive bodies were not retained; this limit is preserved in the reviewed audit. A passed workflow gate can include an explicitly supported bounded outcome or unknown rather than a newly discovered website or appointment.


## December 3 onboarding cohort

The progress table also tracks the 21 D-0099 schools in `onboarding-snapshot.json`. The updater retains exact gate results, code pins and roster-year gaps, and can recount available native packages with the same coverage definitions and score weights as the original 40. Native schools join the ranking; scores stay provisional while census review or a stable native build receipt is missing. Schools without a usable native package retain unknown scientific denominators and receive provisional credit only for verified gates. Roster entries are not PI admissions. The original 40 measured rows retain their own source snapshots and ranking recipe.

Refresh the tracked cohort with the same configured interpreter/import environment used by `refresh.py`:

```sh
PYTHONPATH="$PWD/tools" CS_ATLAS_TOOLS="$PWD/tools" CS_ATLAS_SCHOOL_CONFIGS="$PWD/schools" "$CS_ATLAS_PY" reports/schools/easy-wins-20261126/refresh_onboarding.py --native
"$CS_ATLAS_PY" reports/schools/easy-wins-20261126/render.py
```

The default checks stages 0 and 1. Add `--stages 0 1 2 ...` as later stages are performed; the renderer retains the exact evaluated gates and lists the remaining stages as not run. This refresh writes report evidence only and does not build, collect, admit PIs or release a school.

The NYU-only refresh is bound in `NYU-STAGE5-REFRESH-EVIDENCE-20261206.json`. Its December 6 measurement replaces only NYU; all other scientific and code-discovery observations and the 21-school onboarding source are preserved with their earlier times.

The UCSD-only refresh is bound in `UCSD-STAGE5-REFRESH-EVIDENCE-20261207.json`. Its December 6 measurement replaces only UCSD; all other scientific and code-discovery observations and the 21-school onboarding source are preserved with their earlier times.

The PKU-only refresh is bound in `PKU-STAGE5-REFRESH-EVIDENCE-20261207.json`; other scientific and code observations retain their prior times.

To remeasure only some onboarding schools, run `PYTHONPATH="$PWD/tools" "$CS_ATLAS_PY" reports/schools/easy-wins-20261126/refresh_partial.py tau tum`. Every other row keeps its own measurement. The December 7 run remeasured Tel Aviv, TUM, UC Irvine and UVA, whose stage 3 had landed after their previous rows.

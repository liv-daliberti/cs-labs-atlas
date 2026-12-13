# Current all-school progress — December 12, 2026

[All-school table](table.md) · [CSV](table.csv) · [Machine-readable snapshot](snapshot-ranked.json) · [Validation](validation.json)

**Measured coverage: 105/105 schools; none remain unmeasured.** The final expansion measures source-backed private native candidates for HUST (174 PIs) and Korea University (11 PIs). These are measured populations, not completed censuses or research releases: census, identity, student and paper review remains open where shown. HUST uses the owner-approved listing-continuity trial; Korea retains 55 historical handbook assertions as non-admitted source records. Canonical school inputs and packages were not promoted. The other 103 schools retain their observations and individual timestamps. [Final expansion evidence](FINAL-TWO-MEASURED-EVIDENCE-20261213.json) records the packages, source hashes and validation.

The preceding expansion added CUHK Shenzhen, Sun Yat-sen, Fudan, UCL and Minnesota. [Earlier expansion evidence](EIGHTH-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added Rice, Beihang, POSTECH, TU Darmstadt and Delft. [Earlier expansion evidence](SEVENTH-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added Duke, Ohio State, UNC Chapel Hill, Hong Kong Polytechnic and UC Davis. [Earlier expansion evidence](SIXTH-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added Texas A&M, MBZUAI, Imperial, UC Santa Barbara and CityU Hong Kong. [Earlier expansion evidence](FIFTH-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added Buffalo, Colorado Boulder, Hong Kong, Renmin and Monash. [Earlier expansion evidence](FOURTH-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added Yale, UIC, UCF, Sydney and UBC. [Earlier expansion evidence](THIRD-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added ASU, Boston University, George Mason, Simon Fraser and UC Santa Cruz. [Earlier expansion evidence](NEXT-FIVE-MEASURED-EVIDENCE-20261212.json).

An earlier expansion added NC State, TU Wien, Brown, CISPA and Singapore Management University. [Earlier expansion evidence](MEASURED-EXPANSION-EVIDENCE-20261212.json).

**Original first 100: stage 0 100/100; stage 1 100/100; full historical roster coverage 44/100, with 584 incomplete department-years.** Across all 105 configured schools, stages 0 and 1 pass for 105 and 105 respectively. [Refresh evidence](ALL-SCHOOL-REFRESH-EVIDENCE-20261212.json) binds the measurements, source hashes and generated artifacts.

The table now covers every configured school, with a separate, fixed original-100 subtotal for the overnight stage 0/1 work. Each school shows stage 0 and stage 1 explicitly, alongside **open / partial historical roster years**. Stage 1 tests whether each department has a roster source; a passing gate does not mean its historical roster coverage is complete. Open and partial department-years receive no historical-completeness credit.

Available native packages are recounted using the established PI, student-role, paper and home/website definitions. All stages 0–9 are evaluated for nonempty native packages; schools awaiting a native package retain unknown scientific denominators, receive provisional credit only for evaluated gates, and list later stages as not run. Existing source co-reference warnings remain in force. This report does not admit faculty, rebuild scientific packages, or publish a release.

Scores retain the formula: 30% student coverage, 20% PI-paper coverage, 20% resolved homes/websites, 20% gates and 10% qualifying local-copy coverage. A resolved home/website outcome can include a supported bounded reason. It does not guarantee a working lab website. Native PI and stage-3 process inventories can differ.

Copy recounts use the exact current paper inventory and native quality/identity checks. Counters and new quality-cache entries stay inside this report; existing collectors and shared counters are preserved. Each scientific observation retains its own time and source signatures. Stage 11 code-discovery observations keep their independent measurement times; stale or absent results remain explicitly unmeasured. See [the collection process](../../../docs/PAPER-CODE.md).

The Live column retains the independently observed provisional website baseline in `website-publication.json`. It is not a fresh deployment check or research-release approval. Scientific scores and website publication remain separate observations.

`atlas submit reports/schools/easy-wins-20261126/refresh.slurm` runs the all-school recipe on a compute node, pinned to the submitted revision. `refresh_all.py` uses three worker processes and per-school checkpoints, then `render.py` regenerates the table and CSV. `--resume` reuses only checkpoints from the same revision whose recorded native/source inputs still agree. `first100-cohort.json` fixes the comparison cohort. `onboarding-snapshot.json` now records every additional school outside the original 40, preserving the original cohort's reviewed notes.

The December 12 full recount used pinned generator commit `6caa2aa833e55d7c5785b383af30c15eff9e5e11` on `agent/table-refresh-1212`. That branch clears superseded partial-refresh labels and recounts Stage 11 from existing reviewed evidence into the report snapshot. The generator fixes remain on that branch; they have not been merged into main. The previous uncommitted report and full per-school checkpoints are preserved in `scratch/table-refresh-1212/` under the project root.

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

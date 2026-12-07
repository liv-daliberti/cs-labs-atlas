# Max Planck computing institutes publication recovery — 2016–2026

The rebuilt package contains **5,017 PI–paper links across 140 of 154 labs**, up from 93 links across 4 labs. The distinct-paper export groups 4,325 DOI/native bibliographic records (4,328 native work IDs). All 154 accepted PI records, all 93 original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 1,043 | 408 | 346 | 41 |
| 2017 | 1,052 | 345 | 309 | 42 |
| 2018 | 1,053 | 390 | 334 | 51 |
| 2019 | 1,214 | 401 | 351 | 55 |
| 2020 | 1,300 | 455 | 409 | 60 |
| 2021 | 1,391 | 493 | 443 | 67 |
| 2022 | 1,556 | 510 | 435 | 73 |
| 2023 | 1,792 | 519 | 431 | 71 |
| 2024 | 1,711 | 485 | 408 | 74 |
| 2025 | 1,785 | 495 | 411 | 71 |
| 2026 | 1,325 | 516 | 451 | 65 |

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made 301 calls and found 1,774 novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the 15,222 inventory associations has a final status: 5,182 match native records and 10,040 remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

Identity proposals were individually reviewed against retained full institute bylines, official bulk-bibliography records and owned pages. Three low-volume identities omitted by the initial proposal threshold were recovered. Unresolved duplicate census aliases and ambiguous author clusters stay held; this batch preserves the 154 accepted source records. Only the four chartered computing institutes count as at-school authorship; the Max Planck Society parent and other institutes do not establish that scope.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated institute rosters and individually reviewed explicit group-leadership or director appointment histories. A professor title is not required by the MPG charter. Unproved appointment gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

Source-access refusals and failed transports are retained and respected. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `identity-integration-review.json` and `review-decisions.json` document accepted identities and unresolved holds; `identity-primary-originals.json.gz` retains owned primary evidence. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.

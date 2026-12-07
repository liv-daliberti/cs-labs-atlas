# Edinburgh publication recovery — 2016–2026

The rebuilt package contains **5,878 PI–paper links across 186 of 190 labs**, up from 33 links across eight labs. The distinct-paper export groups 5,252 DOI/native bibliographic records (5,258 native work IDs). All 190 accepted PIs, all 33 original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 805 | 213 | 202 | 56 |
| 2017 | 898 | 311 | 294 | 71 |
| 2018 | 987 | 29 | 29 | 5 |
| 2019 | 1,054 | 405 | 372 | 85 |
| 2020 | 1,260 | 546 | 502 | 96 |
| 2021 | 1,328 | 579 | 525 | 104 |
| 2022 | 1,329 | 487 | 452 | 105 |
| 2023 | 1,534 | 695 | 612 | 116 |
| 2024 | 1,541 | 697 | 619 | 136 |
| 2025 | 1,832 | 852 | 745 | 141 |
| 2026 | 1,461 | 1,064 | 906 | 164 |

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made 295 calls and found 2,025 novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the 14,029 inventory associations has a final status: 6,067 match native records and 7,962 remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

All automatic and ambiguous author proposals were reviewed against full original bylines, subject venues, ORCIDs and primary bibliographic context. Medical and particle-physics namesakes remain excluded. The Engineering Istvan Gyongy uses only the previously verified owned ORCID; the Mathematics author is distinct. Conflicting or weak extra author clusters stay held. Publication aliases require original owned-page or official bibliography evidence.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated faculty rosters and individually reviewed explicit faculty chronologies. Edinburgh's existing listing-continuity setting remains false; the missing 2018 roster and other unproved gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

Source-access refusals are retained and respected. The Research Explorer host refusal prevents further direct requests there; independently permitted owned homepages and retained sources supply additional evidence. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `review-decisions.json` and `identity-integration-review.json` record identity review. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.

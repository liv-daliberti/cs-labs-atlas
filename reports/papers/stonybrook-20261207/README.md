# Stony Brook publication recovery — 2016–2026

The rebuilt package contains **2,569 PI–paper links across 112 of 125 labs**, up from 73 links across 8 labs. The distinct-paper export groups 2,372 DOI/native bibliographic records (2,372 native work IDs). All 125 accepted PI records, all 73 original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 792 | 155 | 141 | 23 |
| 2017 | 849 | 178 | 166 | 20 |
| 2018 | 841 | 164 | 156 | 22 |
| 2019 | 954 | 212 | 201 | 27 |
| 2020 | 977 | 217 | 199 | 22 |
| 2021 | 993 | 201 | 188 | 25 |
| 2022 | 1,025 | 187 | 171 | 29 |
| 2023 | 1,067 | 184 | 170 | 27 |
| 2024 | 1,153 | 225 | 210 | 28 |
| 2025 | 1,198 | 251 | 229 | 31 |
| 2026 | 944 | 595 | 541 | 96 |

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made 221 calls and found 1,054 novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the 10,793 inventory associations has a final status: 2,660 match native records and 8,133 remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

Identity proposals are reviewed against retained full school bylines, official bulk-bibliography records and owned pages. Original responses and source evidence are retained. Unresolved identities remain flagged. Institutional attribution follows the charter's identifiers and byline rules; the accepted PI set is preserved.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated university rosters and individually reviewed explicit faculty or independent PI appointment histories. Unproved appointment gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

Source-access refusals and failed transports are retained and respected. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `identity-integration-review.json` and `review-decisions.json` document accepted identities and unresolved holds; `identity-primary-originals.json.gz` retains owned primary evidence. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.

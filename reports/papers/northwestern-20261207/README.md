# Northwestern publication recovery — 2016–2026

The rebuilt package contains **5,404 PI–paper links across 126 of 127 labs**, up from 1,529 links across 109 labs. The distinct-paper export groups 4,933 DOI/native bibliographic records (4,933 native work IDs). All 127 accepted PIs, all 1,529 original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 715 | 286 | 269 | 39 |
| 2017 | 720 | 255 | 242 | 42 |
| 2018 | 759 | 255 | 238 | 45 |
| 2019 | 886 | 442 | 406 | 66 |
| 2020 | 1,003 | 466 | 431 | 73 |
| 2021 | 925 | 479 | 439 | 75 |
| 2022 | 992 | 500 | 466 | 76 |
| 2023 | 1,162 | 572 | 514 | 87 |
| 2024 | 1,319 | 650 | 579 | 97 |
| 2025 | 1,387 | 682 | 624 | 97 |
| 2026 | 1,189 | 817 | 725 | 108 |

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made 210 calls and found 1,197 novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the 11,057 inventory associations has a final status: 5,559 match native records and 5,498 remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

This second pass preserves existing aliases, exclusions and mixed-cluster holds. One newly recovered identity, Sidhanth Mohanty, is supported by an exact full Northwestern byline, identical DOI and matching original DBLP author ORCID and theory bibliography. Other new proposals remain leads. No faculty dates are inferred from bibliographic identity. Complete-window queries use reviewed author IDs and trusted ORCIDs.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated faculty rosters and individually reviewed explicit faculty chronologies. Northwestern's existing listing-continuity setting remains false; unproved gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

Source-access refusals and failed transports are retained and respected. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `identity-extension-review.json` documents the one source-reviewed identity extension; other first-pass bindings remain unchanged. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.

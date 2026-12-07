# Rutgers publication recovery — 2016–2026

The rebuilt package contains **3,183 PI–paper links across 120 of 126 labs**, up from 2 links across 1 labs. The distinct-paper export groups 3,067 DOI/native bibliographic records (3,067 native work IDs). All 126 accepted PI records, all 2 original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

The full 2016–2026 faculty bibliography contains **10,951 source-linked entries across all 126 listed faculty**: 8,969 research records from exhausted reviewed-author queries plus 1,982 additional official DBLP records. [Full faculty bibliography](faculty-bibliography-combined-2016-2026.csv) · [API query receipts](takeover-bibliography-result.json) · [Faculty gap queue](takeover-faculty-gaps.csv). This export includes work at every affiliation; editions can remain separate. Datasets, editorials, abstracts and journalistic commentary are excluded by the recorded quality filters. Every row has a paper URL.

The owner-requested takeover recovered **1,300 additional Rutgers PI–paper links** beyond the interrupted 1,883-link trial. All previously admitted links, all 126 faculty and all student records were preserved. [Verified appointment repairs](takeover-period-review.json) cover 22 faculty; dated CVs and archived pages retain their actual observation bounds. [Exact takeover preservation result](takeover-result.json).

The 6 remaining zero-link labs are named in the gap export. Their bibliographic candidates remain visible; an empty admitted lab is not a finding that the person published no papers.

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 810 | 242 | 234 | 33 |
| 2017 | 750 | 243 | 238 | 32 |
| 2018 | 782 | 245 | 243 | 33 |
| 2019 | 838 | 276 | 273 | 34 |
| 2020 | 838 | 297 | 284 | 36 |
| 2021 | 932 | 260 | 250 | 36 |
| 2022 | 945 | 256 | 243 | 35 |
| 2023 | 986 | 290 | 280 | 49 |
| 2024 | 984 | 285 | 275 | 56 |
| 2025 | 1,100 | 279 | 269 | 50 |
| 2026 | 792 | 510 | 478 | 103 |

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made 195 calls and found 1,057 novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the 9,757 inventory associations has a final status: 3,251 match native records and 6,506 remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

Identity proposals are reviewed against retained full school bylines, official bulk-bibliography records and owned pages. Original responses and source evidence are retained. Unresolved identities remain flagged. Institutional attribution follows the charter's identifiers and byline rules; the accepted PI set is preserved.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated university rosters and individually reviewed explicit faculty or independent PI appointment histories. Unproved appointment gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

The [archived catalogue review](catalogue-roster-review.json) maps 255 faculty entries in 109 retained catalogue pages. Those multi-year editions remain unaccepted date leads: their edition starts are not treated as observed faculty years. Individually dated primary biographies are reviewed separately.

Source-access refusals and failed transports are retained and respected. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `identity-integration-review.json` and `review-decisions.json` document accepted identities and unresolved holds; `identity-primary-originals.json.gz` retains owned primary evidence. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.

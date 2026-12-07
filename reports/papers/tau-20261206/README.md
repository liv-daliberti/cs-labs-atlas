# Tel Aviv publication recovery — 2016–2026

The rebuilt native package contains **3,196 PI–paper links across 108 of 108 labs**, up from 27 links across 5 labs. The distinct-paper export contains 3,060 bibliographic records after grouping DOI or native identifiers (3,063 distinct native work IDs before DOI grouping). All 27 original links, all faculty and all student records were preserved. Every requested year, 2016 through 2026 inclusive, is represented.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

## Coverage by year

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with admitted papers |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 662 | 224 | 210 | 34 |
| 2017 | 655 | 153 | 149 | 26 |
| 2018 | 707 | 200 | 198 | 29 |
| 2019 | 744 | 289 | 270 | 50 |
| 2020 | 841 | 250 | 246 | 40 |
| 2021 | 811 | 280 | 272 | 44 |
| 2022 | 919 | 327 | 317 | 56 |
| 2023 | 828 | 251 | 244 | 48 |
| 2024 | 871 | 311 | 300 | 50 |
| 2025 | 844 | 297 | 288 | 52 |
| 2026 | 806 | 614 | 569 | 100 |

## What was searched and admitted

The search covered all 108 existing PIs and all years 2016–2026, using the retained Tel Aviv OpenAlex snapshot, original profiles and publications from the official DBLP bulk dump, and OpenAlex author queries across the entire window. The full-window query made 111 calls and found 1,372 additional source associations. Original API responses and their hashes are retained. These associations include duplicate bibliographies and paper versions, so they are not all additional distinct papers. The frozen institution sweep was preserved; source responses created after its cutoff were reviewed separately under D-0073.

The first isolated trial recovered 495 links and was almost entirely 2026. This final rebuild adds verified historical evidence: **46 faculty appointment histories**, **104 dated roster entries**, and **34 dated personal-page, faculty-navigation or author-biography proofs**. Exact original source bytes were hash-verified before applying each decision. Appointment dates come from explicit original biographies or CV chronologies; dated faculty quotes prove individual years. Dated roster and personal-page quotes prove their recorded calendar years; unproved gaps remain flagged. No appointment dates are inferred solely from publication years. Tel Aviv’s existing listing-continuity setting is preserved.

Author identities were reviewed against names, publication fields, raw authorships, source-owned homepages, original DBLP XML, school coauthors and ORCID compatibility. The initial identity review supports 107 OpenAlex and 85 DBLP bindings; the native identity pass can add independently supported bindings. Eleven incompatible Cohen candidate IDs remain rejected. A conflicting Gil Cohen cluster remains marked for per-work evidence. Primary sources support the publication aliases Sharon Shoham and Rafael Pass. Eight original faculty quotes were also repaired from their retained, hash-verified named headings.

All additions pass the regular native identity, authorship, appointment, paper-type and edition checks. Software, invited-talk-only records and the policy-report lead are held for the appropriate type or scholarly-paper review. Closed appointments retain the source's date precision, including Tamir Bendory's 2026 move. There are no changes to the set of accepted faculty or student records.

## Reading the complete inspected set

All **8,688 inventory associations** have a final native status: 3,192 match admitted native records and 5,496 remain flagged. Every native association is represented in the inventory, including initial-only or reversed bylines absent from the original strict-name search. `papers-admitted.csv` is the exact native link set; `papers-distinct.csv` groups DOI or native IDs and lists the associated PIs. Source associations can outnumber admitted links because bibliographic versions are retained.

`papers-flagged.csv` identifies namesake or mixed author clusters, unbound identities, unproved institutional authorship, missing appointment proof, possible alternate versions and other native filters. A flag is a review lead, not an exact transcript of every builder rejection. These are the complete inspected results from the recorded sources, not a claim that every paper ever published by each lab has been found. Missing or inaccessible evidence and unresolved affiliations remain visible for follow-up. Other schools' recorded table observations were preserved.

## Receipts and reproduction

`receipt.json` pins original input hashes and source counts. `review-decisions.json` and `identity-integration-review.json` record author decisions. `faculty-history-review.json`, `history-decisions.json` and `person-history-decisions.json` retain approved date evidence; `named-year-source-review.json` records the original eight quote repairs. `all-years-api-review.csv` records each full-window source review, while `all-years-api-source-works.jsonl.gz` retains the original work responses. `late-review.json` retains the initial current-year review.

`trial-preservation-2026-only.json` records the initial limited trial; `trial-preservation.json`, `integration-result.json`, `native-validation.json` and `integration-manifest.json` record the full-window rebuild, preservation checks and final file hashes. The collection and integration scripts alongside this report use the repository's source-access policies, native path routing, isolated trial roots and commit-pinned Slurm jobs.

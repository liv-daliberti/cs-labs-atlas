# Tel Aviv publication recovery — 2026-12-06

Recovery for all 108 native PIs using the retained Tel Aviv OpenAlex snapshot, the official DBLP bulk dump and a bounded search for newer 2026 works. The search window is 2016–2026. Candidate associations enter native totals only through the regular identity, authorship, appointment and paper-type checks.

## Evidence and decisions

- The baseline contains 27 PI–paper links across five labs. All 108 labs have candidate records in the retained sources. `papers.csv` merges identical DOI records, or an unambiguous same-year normalized title; it is an inventory of bibliographic associations, including versions, rather than a count of research projects.
- The identity pass reviews names, publication fields, retained source authorships, original DBLP profile XML, source-owned homepage links and school coauthors. It supports 85 DBLP bindings and 107 OpenAlex bindings. Eleven incompatible Cohen candidate IDs remain rejected. A Gil Cohen cluster with conflicting provider and raw-source ORCIDs is held for per-work evidence.
- Official source evidence connects Sharon Shoham Buchbinder to the publication name Sharon Shoham, and Rafael Nat Josef Pass to Rafael Pass. The alias sources and original bibliographic records are retained.
- Eight accepted faculty records had source quotes omitting the faculty heading/name. The repair verifies each saved page's original SHA-256 and restores exact named excerpts. Seven quotes prove 2026; Omer Levy's quote retains its original 2020 year. No faculty interval is inferred, and no faculty or PI eligibility decision changes.
- Fifteen budgeted OpenAlex calls checked current-year works for the labs without strict-name 2026 snapshot candidates. Seven newer works for four PIs were individually reviewed under D-0073, including exact school authorships. Original API responses and their hashes are retained. The two optics entries are publisher-labelled technical-digest papers with a PDF article and named Tel Aviv affiliation. The frozen school sweep is preserved.

## Reading the results

`papers-flagged.csv` records each discovery association's final native admission or remaining flags. `integration-lab-summary.csv` compares admitted links for every lab. `labs-without-admitted-papers.csv` identifies the remaining coverage gaps. Historical records without a proved appointment year stay flagged, even when their author identity is established. Source coverage is bounded by these retained bibliographic sources and the described newer-work queries.

`receipt.json` pins the original input hashes and discovery counts; `identity-integration-review.json` records author decisions; `named-year-source-review.json` records the quote repairs; `late-proposals.json` and `late-review.json` record the newer-work review. `integration-result.json`, `trial-preservation.json`, `native-validation.json` and `integration-manifest.json` record the actual rebuild, preservation checks and final file hashes.

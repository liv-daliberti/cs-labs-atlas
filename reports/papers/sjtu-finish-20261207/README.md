# SJTU remaining paper-case review

The final 23 empty-paper cases were reviewed. Seventeen labs gain 26 qualifying lab–paper links; six remain empty with source-specific holds. The canonical package now has papers for 455 of 461 PI labs.

| Measure | Before | After |
| --- | ---: | ---: |
| Labs with papers | 438 | 455 |
| Empty labs | 23 | 6 |
| Lab–paper links | 18,522 | 18,548 |
| Existing student–paper links | 4,413 | 4,413 |

`lab-summary.csv` lists the 17 recovered labs; `papers-added.csv` and its gzip contain all 26 new links. They represent 25 work keys, including existing work keys shared with other labs. All original paper rows, student records and links, non-target PI records, protected fields and copy decisions are preserved. Six schemas and exact per-lab counts passed. Independent source projection review passed 739 checks; independent final integration review passed 498 checks with no findings.

The first native rebuild qualified 15 labs and the expectation guard stopped promotion. Two faculty-year excerpts omitted the person’s literal name. Independently approved expanded verbatim excerpts from the same originals corrected that representation without changing the historical facts, appointment intervals or scientific gates. The separate final native run `32774937` and additive promotion `32774951` completed successfully. Their inputs, failed first result and guarded application receipts are retained. Three article-opening proofs preserve original PDF hashes; Liu Ning’s publisher PDF explicitly uses physical page 5 as article page 1 after four front-matter pages.

`held-cases.json` and CSV document Bai Shi, Bo Chen, Chengzhang Li, Qingsheng Ren, Shuai Xiao and Gang Xiong. These are bounded reviewed-source findings, not universal claims that the people have no papers. Timing, retained editions, missing in-window credits and the unchanged hard author-ID exclusion remain explicit. No policy waiver or global author-cluster/ORCID grant was introduced.

Reviewed source changes landed and were pushed to development as `eaaedb55f3a32dee512a2325a34f53ff85f11371` after 7,220 tests passed and 25 skipped, lint, 61 charter checks and a clean history secret scan. Final package/report landing and public website verification are recorded in the publication receipts. Student coverage and school-wide accuracy review remain in progress; this is a paper-case pass.

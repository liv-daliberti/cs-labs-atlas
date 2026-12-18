# Carnegie Mellon University, stage 4: periods

CMU is a released school: its stage-4 overrides live in the shared `hierarchy/reviewed/census-overrides.json` (section `cmu`). This file holds the source-ladder log.

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 46 UNRESOLVED PIs. After: **8** (38 PIs closed; nothing marked accepted). Gate run with the D-0149 gate change (branch `agent/s4-gate-partial`) on this worktree's files.

**What the sources are.** No new Wayback request was needed. The school's listings capture store (`schools/cmu/listings/raw/captures.sqlite`, 950 kit-stored 200 pages dated 2016-2026) already holds dated pages that the roster step never read as listings:
- SCS, ECE and ME **course-catalog** pages (`coursecatalog.web.cmu.edu`, 2016-2026, 2-3 captures a year), each listing faculty as "NAME, Title, Unit - Ph.D. ...". The capture date is the evidence date.
- ECE faculty and courtesy-faculty lists (2018-2024), ME directory (2019-2024), ISRI core-faculty list (2019-02-02), RI faculty list (2017-08-29, 2023-09-21), CSD faculty directory (2020-10-31, 2021-04-20, 2022-05-25), HCII faculty list (2022-2024), SCS directory JSON (2025-08-26).
- sha256 values are those of the stored raw bytes in the listings store (not `school-captures.sqlite`, which holds none of these pages).

**Closed (gap_year_evidence, one item per dated page, each with its `proves_years`).** 2018 SCS catalog (captures 2018-04-01/03) and ECE catalog or ECE faculty list (2018-07-17) close 2018 for the CSD/LTI/ECE PIs; the RI faculty list of 2017-08-29 closes 2017 for the RI PIs; 2020-2022 close through the SCS/ECE/ME catalogs, the ECE lists and the CSD directory captures of 2020-10-31, 2021-04-20 and 2022-05-25 (Procaccia, Jordan, Hui Zhang, Fatahalian 2022). Aaron M Johnson (ME, courtesy ECE) is proven 2018-2024 by the ME catalog and directory; Stetten (adjunct RI) 2017-2025 by the RI list and SCS catalogs. Holstein 2022-2024 (HCII list, "Assistant Professor"), Le Goues 2019 (ISRI core-faculty list), Jean Oh 2017 (RI list), Lin 2025 and Stentz/Francis 2025 (directory JSON, courtesy). A fully closed PI keeps no `unproven_years`; a period was not written because the last listed year is not always the PI's last year and an open-ended period would overstate it.

**Still UNRESOLVED (8):**
- (Closed by coordinator ruling 2026-12-11) Dana Scott 2018, 2020-2022: SCS catalog "Professor Emeritus" lines, recorded as `emeritus_listing_same_status` because his census rank is itself emeritus.
- Angel Jordan 2017-2018 stays UNRESOLVED: the SCS catalog lists him only as "University Professor Emeritus", and his census basis is mostly ladder, so the emeritus ruling does not apply (coordinator 2026-12-11). 2020-2022 are closed by the CSD list.
- Kayvon Fatahalian 2020-2021: CSD lists of 2020-10-31 and 2021 and the SCS/ECE catalogs do not name him.
- Anthony Stentz 2021-2024: RI faculty lists 2021-04-13 to 2024-10-01 and SCS catalogs do not name him.
- Wenshan Wang 2020-2022 and Jonathan Francis 2022-2024: no stored capture names them (postdoc/student years before a first faculty or scientist row).
- Veronica Hinman 2025: no stored 2025 capture of CBD or Biological Sciences pages names her.
- Chenyan Xiong 2018-2022 and Ji Zhang 2017: the census span starts from 2016-2017 PhD-student rows (Xiong's first professor listing is 2023; Zhang is a postdoc in 2019, scientist from 2020); not faculty years.
- Also open in the override file but not listed by the gate: Joern Dengjel 2019-2020 (CBD visiting-faculty page lists him under "Past Visiting Faculty", an inactive year) and 2022-2023 (no capture); Holstein 2021 (HCII list gives the name with no title).

**Wayback:** one kit CDX attempt (exact URL of the PI's own or lab page for Hinman 2025, Fatahalian 2020-21, Wang 2020-22, Stentz 2021-24) got no answer in 8 minutes from the shared slot; stopped. Xiong, Ji Zhang, Francis and Wang stay open on the span rule (pi_years), a separate tool task.

**Store:** the 52 changed rows were recorded into the real cmu evidence store and synced; the committed view equals the store export.

## Source ladder round 2 (D-0143, D-0148, D-0149, D-0151, 2026-12-11)
Gate 4 before: 8 UNRESOLVED PIs (D-0149 gate). After: **7**. Hinman is closed; nothing is marked accepted. Gate run with the D-0149 gate (`agent/s4-gate-partial`) on this worktree's files.

**Closed.** Veronica Hinman 2025: the Wayback capture of the Biological Sciences faculty page of 2025-04-26 lists her under "Adjunct Faculty" as "Professor of Biology, Director Whitney Laboratory for Marine Bioscience" (stored, sha256 ec5b6ee5...). She left the headship for the University of Florida's Whitney Laboratory on 2025-01-01 (UF release, 2024-07-26), so 2025 is an adjunct listing, not a ladder year (owner decision).

**Correction of round 1 (Angel Jordan).** Round 1 closed Jordan 2020-2022 on CSD lists reading "Sandholm, Tuomas Angel Jordan Professor of Computer Science". "Angel Jordan Professor" is an endowed chair (Sandholm; in ECE Grover and Fanti), not the person. Those three items are withdrawn. The same chair-name trap is the source of his census 2019 and 2023 "ladder" listings. Every genuine line about him says "University Professor Emeritus" (SCS catalog 2016-2018, ISRI affiliated-faculty 2016-2022). He stays UNRESOLVED for 2017, 2018, 2020, 2021, 2022; the owner decides whether he is an emeritus PI (then those lines close the gap) or the chair-name years are dropped.

**Still UNRESOLVED (7).**
- Fatahalian 2020-2021: his own page (live) is a "Moved to Stanford" stub with no year; the course host does not resolve; the `~` paths are robots-barred for the live kit. Public Stanford course pages show him teaching there in 2020 (not stored, not cited). He was probably away from CMU these years. Wayback CDX for his page: no answer in the session.
- Stentz 2021-2024: own page and RI person page robots-barred (live); no dated source. Wayback CDX: no answer.
- Wang 2020-2022: no own-page span; first RI faculty row 2023-09-21. Francis 2022-2024, Xiong 2018-2022, Ji Zhang 2017: span artefacts from student rows (S4-SPAN-PRESTUDENT-1211); no source names them faculty.
- Jordan: see above.

**Wayback:** the shared slot answered one CDX query in about 8 minutes and one capture in about 12; the rest got no answer in the session.
**Store:** the 8 changed rows were recorded into the real cmu evidence store (superseding the round-1 rows) and synced; the committed file equals the store export.

## Searched, no source sweep (D-0191, 2026-12-17, task CMU-SNS-1217)
Gate 4 before: 7 UNRESOLVED PIs. After: 1 (Angel Jordan). Six PIs carry `searched_no_source` (rounds 2: the D-0143 ladder and round 2, both 2026-12-11; every open year is logged in each PI's `gap_ladder`), recorded through the evidence store: Fatahalian 2020-2021 (away from CMU, absent from every CSD list and SCS/ECE catalog), Francis 2022-2024, Wang 2020-2022, Xiong 2018-2022 and Ji Zhang 2017 (years before a first faculty row; student/postdoc years), Stentz 2021-2024 (not on the RI lists or SCS catalogs 2021-2024; own pages robots-barred). Their papers of those years are not admitted.
Left open: Angel Jordan 2017-2018, 2020-2022. The only genuine lines name him "University Professor Emeritus"; whether he is an emeritus PI (then those lines close the gap) or the chair-name years are dropped is the owner's pending ruling (CMU-CENSUS-JORDAN-1211), so no mark was written.

## D-0197(4) check for Angel Jordan (2026-12-17)

Gate 4 before: 1 open. After: 1 open (unchanged; no period written).

D-0197(4) says emeritus years are not appointment years and a period ends at the last active year. For Angel Jordan every genuine line already cited above (SCS catalog 2016-2018, ISRI affiliated-faculty 2016-2022) reads "University Professor Emeritus", i.e. he was already emeritus in the first year any source shows him, so the only "last active year" lies before 2016. No source in the school capture stores or the cited evidence states a retirement or emeritus year, and his census 2019 and 2023 listings come from the chair-name trap ("Angel Jordan Professor" is Sandholm's endowed chair), so they are not his. A period ending in an invented year would be unsupported; none was written and he stays UNRESOLVED for 2017, 2018, 2020-2022. To close him the owner needs either a dated emeritus-appointment statement (a CMU obituary or university history page would carry it; not fetched here) or a ruling that his census row is dropped as a non-faculty emeritus (listing years then no longer count). Gate note: `period_basis` treats a reviewed `periods` entry as closing the PI regardless of listing years, so a period with a dated end would close him once such a statement exists.

## Coordinator ruling for Angel Jordan (claude-s4-1217, 2026-12-17)
Gate 4 before: 1 open. After: **0 (pass)**. Under D-0197(4) emeritus years are not appointment years, and post-retirement listing years are not gaps. His open years 2017, 2018 and 2020-2022 were searched in two ladder rounds (2026-12-11, each year logged in `gap_ladder`) and in the D-0197(4) check above. Every source names him only as "University Professor Emeritus", so they carry `searched_no_source` (decision D-0197, rounds 2), recorded through the cmu evidence store (row 4637 superseded). No end year was invented, and his papers of those years are not admitted.

## Virgil Gligor gap years (D-0187, 2026-12-18, task CMU-S4GLIGOR-1218)
Gate 4 before: 1 open (Virgil Gligor, no period, listing years 2016, 2017, 2019, 2023-2025; holes 2018, 2020, 2021, 2022), since the stage gate admits reviewed `is_pi` override rows (37c5b8573). After: **0 (pass)**.

His census listings come from the CSD faculty directory ("Affiliated Faculty", from 2022-2025 "Professor, Affiliated Faculty"). Both sources below were already stored (listings/raw/captures.sqlite), so no Wayback request was made.
- 2018: ECE faculty directory, capture of 2018-04-12 ("Professor – ECE; Co-Director – CyLab") and 2018-07-17 ("Professor"). The CSD directory has no 2018 capture in the stores.
- 2020, 2021, 2022: ECE faculty directory ("Professor") on 2020-10-25, 2021-04-10 and 2022-03-09; other copies of the CSD directory on 2020-10-31, 2021-04-20 ("Affiliated Faculty") and 2022-05-25 ("Professor, Affiliated Faculty").
Recorded as `gap_year_evidence` on his cmu entry in the shared hierarchy/reviewed/census-overrides.json (D-0149; no period written), with a `gap_ladder` note per year. All eight sha256 values were re-checked in the school capture stores.

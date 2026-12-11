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

# University of Illinois Chicago: stage 1 (sources and captures), 2026-12-10

Task UIC-S1-1210, branch agent/uic-s1. Scope D-0135. No census, no stage 2.

## Departments and slots
- CS (College of Engineering), coverage full: one slot, "CS faculty" (kind main). ECE, MSCS, IDS and BHIS are `[[affiliated_units]]` and get no slots (stage 2).

## URL eras, formats, fixtures
| era | URL | format | evidence |
|---|---|---|---|
| 2016-2018 | cs.uic.edu/faculty/ | uic_cs_profile_teaser | no archived capture (see gaps) |
| 2019-2026 | cs.uic.edu/faculty-staff/faculty/ | uic_cs_profile_teaser | exact-URL CDX: 39 200 captures 2019-01-08..2026-10-22, every half-year 2019H1..2026H1 |

- One WordPress site throughout (the stage-0 URL was right for 2019 on; the faculty-staff path first appears 2019-01-08). No move to engineering.uic.edu was seen.
- Format `uic_cs_profile_teaser` (appended to tools/listing_formats.py): one `article.profile-teaser` per person; `span._name` prints "Last, First" (kept as quote_name), `span._academic-title`, `div._department`; the phone/e-mail block is never read. Samples parse to 54 (2019-07), 63 (2022-05), 77 (2024-06), 86 (2025-07) entries. Fixtures in tests/test_uic_listing_formats.py are cut from the 2019, 2022 and 2025 captures.
- 2019-07 on the page is a single page with no pager. The first 2019 captures (2019-01) are page 1 of a paged directory: 10 people, pager links /faculty-staff/faculty/2..6 with class `page-numbers` (not recognised by `is_paged`).

## Captures
- Chain 32812553..32812558 (scratch/onboard44-s1-1210/uic-chain.txt). Link 1 completed in 44 min, "uic unplanned slot-halves: 0"; links 2-6 were no-ops. Every half-year 2019H1..2026H2 is planned ok; 2016-2018 are nocapture.
- The reCAPTCHA settings string in the 2024 and 2025 pages triggered the sampler's challenge check ("pending" in discover_listings); the planner stored and used both captures normally.

## Rows and people (CS, distinct names per capture year)
| year | rows | people |
|---|---|---|
| 2019 | 69 | 59 |
| 2020 | 123 | 63 |
| 2021 | 126 | 67 |
| 2022 | 130 | 70 |
| 2023 | 132 | 66 |
| 2024 | 158 | 81 |
| 2025 | 179 | 95 |
| 2026 | 179 | 93 |
1096 rows, 111 distinct people. Rows per half: 2019H1 10 (partial), 2019H2 59, 2020 60-63, 2022 63-67, 2024 77-81, 2025 88-91, 2026 89-90.

## Gap closing, 2026-12-10 (task UIC-S1GAP-1210, branch agent/uic-s1gap)
Owner rule: no accepted gaps. Open half-years before: 2016H1-2018H2 (6) and 2019H1 (partial page 1 of 6). After: 2018H1 and 2018H2 only (UNRESOLVED); 2016-2017 are PARTIAL (names only); 2019H1 is covered.

- 2019H1 (ladder 1, same page other copies): the WordPress pager (`class="page-numbers"`) is not recognised by `is_paged`, so one slot per page file plus a `listing_group` (the HUST/Webplus workaround). Exact-URL CDX gives one 200 capture each of /faculty-staff/faculty/2/ .. /6/ (2019-01-10, 18:37-18:38 UTC; page 1 is the 2019-01-22 capture already stored). Page 6 holds 3 people, so its slot has `min_entries = 3`. 2019H1 now has 53 people (10+10+10+10+10+3), against 54 on the 2019-07 one-page list. Chain jobs 32814258-60, 32814943-44, 32815352-53 (scratch/onboard44-s1-1210/uic-gap-chain.txt).
- 2016-2017 (ladder 3, dated official publication): the undergraduate catalog's Faculty List (catalog.uic.edu/ucat/the-university/faculty/) has a "Department of Computer Science" section: 36 names with degrees, no titles or ranks. Captures 2016-04-14, 2016-10-06, 2017-06-24, 2017-10-01 give 2016H1, 2016H2, 2017H1, 2017H2 (the 2016-12-14 and 2017-10-01 lists are identical, so the 2017-19 edition did not change the CS section). New era slot "CS faculty catalog list", format `uic_catalog_faculty_cs` (appended to listing_formats.py, fixture in tests/test_uic_listing_formats.py cut from the 2016-12-14 capture). The list is names-only and may omit lecturers and recent hires, so these years are recorded PARTIAL in `listing_gaps`.
- Robots: catalog.uic.edu is added as a `wayback-only` host (live root answers HTTP 202 AWS WAF challenge, no bypass). Archived robots.txt read 2016-10-03 and 2017-12-01: group `*` only (Disallow /archive/ and service paths such as /admin/, /courseleaf/, /search/), no AI-crawler group, /ucat/ not disallowed (D-0141). engineering.uic.edu live robots (2026-12-10): `*` disallows /xmlrpc.php, /wp-content/plugins/, /readme.html; no AI group; it was not used.
- Dead ends: the catalog's CS program page (2016-11-10) and College of Engineering page (2017-09-20) carry no faculty list; graduate catalog paths (/gcat/...) have no 200 capture; catalog.uic.edu/ucat/archive-links/ is a link page. cs.uic.edu/by-research-area/, /adjuncts/, /emeritus/, /research-labs/, /our-department/, /staff/ (linked from the 2016-11-20 and 2018-09-14 homepages) have no capture before 2019. A prefix CDX of cs.uic.edu/ for 2016-2018 (text/html, 200, bin/ excluded) lists 2065 URLs, all personal, course and conference pages.
- 2018H1: PARTIAL, names only, edition-dated (second pass 2026-12-10, owner rule no accepted gaps). Slot "CS faculty catalog list" now has `edition = {regex = footer "(c) YYYY-YYYY The Board of Trustees", covers = "academic_year"}`; the 2017-06-24 and 2017-10-01 captures print "(c) 2017-2018", so their 36 names (edition 2017-2018, evidence_basis printed_edition) extend to 2018H1. No new fetches. Gate: roster_years_open 1 -> 0 (year level), edition_dated_halves: CS 2018H1.
- 2018H2: UNRESOLVED (the page text prints no 2018-19 edition; the 2017-2019 PDF is only a link target). Earlier log: no 200 capture of any roster source is dated 2018 (the catalog Faculty List has captures 2017-10-01 then 2019-09-22). Lead: the 2017-19 undergraduate catalog edition ("published and archived in Summer 2017") spans 2017-18 and 2018-19; its PDF (catalog.webhost.uic.edu/ucat/archive/pdf/2017-19-UIC-undergraduate-catalog.pdf, found by a web search; its host did not answer robots.txt from here) needs PDF tooling, and carrying a 2017 list into 2018 needs an owner-approved carry-forward rule (`listing_continuity` is false).
- Step 5 (per-person pages) was judged not worth recording: archived personal pages 2016-2018 exist for only about five current faculty and prove no department listing.

## Parse notes
- Title printed as "Asisstant Professor" (Peihan Miao, 4 rows 2020-2022): kept as printed.
- 16 rows have no department line (Adam Koehler, Diana Diaz, Rigel Gjomemo, Zoa Katok); 28 rows print "Computer Science" instead of "Department of Computer Science"; 8 rows (Michael E. Papka) print an Argonne National Laboratory line as department.
- Lecturers, Clinical, Research, Visiting, Distinguished and emeritus/In Memoriam ranks are on the page; one Dean row. Ranks are for stage 2 to classify.

## Gate
`atlas stage-gate uic 0 1`: stage 0 pass; stage 1 pass after gap closing (departments 1, reviewed_gap_years 3, roster_years_open 1: 2018). Second pass: roster_years_open 0, roster_years_partial 0, edition_dated_halves CS 2018H1; 2018H2 still without data (UNRESOLVED).

## New reviewed files
None.

## Owner questions
1. 2018H2 is UNRESOLVED (2018H1 now edition-dated). Recommend approving a carry-forward of the 2017-10-01 catalog list to 2018H2 (the 2017-19 catalog edition spans AY 2018-19 by its PDF name), flagged as edition-dated evidence; or run the 2017-19 PDF through the dated-evidence tool if the PDF host proves robots-clean.
2. 2016-2017 rest on a names-only catalog list (36 names). Recommend accepting it as PARTIAL, with titles filled at stage 2 from lab pages and papers.

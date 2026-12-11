# UC Santa Barbara: stage 1 PASS (2026-12-10)

`atlas stage-gate ucsb 0 1`: both pass, 1 department, 0 open roster years, 0 reviewed gap half-years after the gap pass of 2026-12-10 (branch `agent/ucsb-s1gap`, below; it was 1: 2020 H1). Scope is D-0135. Hosts are unchanged from stage 0 (no robots finding named our crawler; hosts.json untouched).

## Departments and slots
Only Computer Science is a `[[departments]]` entry (College of Engineering, full coverage). ECE, PSTAT, MAT and TMP are `[[affiliated_units]]` and enter at stage 2; they have no stage-1 slots.

## URL eras, formats, fixtures (`tests/test_ucsb_listing_formats.py`)
| era | URL | format | evidence |
| --- | --- | --- | --- |
| 2016 to 2021 H1 | cs.ucsb.edu/people | `ucsb_cs_any` (`ucsb_cs_table`) | link `/people` read in the 2016 /people/faculty capture; Drupal 7 tables "Faculty" and "Affiliated Faculty" (affiliation column = home department), 51 CDX captures |
| 2021 H2 to 2026 | cs.ucsb.edu/people/faculty | `ucsb_cs_any` (`ucsb_cs_cards`) | Drupal 9/10 cards with Faculty, Affiliated Faculty and Faculty Emeriti views |

The 2016 to 2017 and 2019 /people/faculty captures were not used: 2019-12 has empty title cells. Fixtures are cut from real captures (20160519, 20200808, 20210723, 20240601). Parsed entries equal the page's own row markers in every planned card capture, including 2025 and 2026 (2026 H1: 62 of 62).

## Chain
Jobs 32809801 to 32809806 (listing chain, all COMPLETED; link 1 ended with 0 unplanned slot-halves).

## Rows and people
1,266 rows; 96 distinct printed names in total. Distinct names per year: 2016 49, 2017 54, 2018 59, 2019 63, 2020 64, 2021 74, 2022 63, 2023 66, 2024 68, 2025 69, 2026 68. Faculty-section entries per half-year run 39 to 48 and stay at 42 to 43 in 2025 to 2026. Affiliated Faculty entries (8 to 16 per half-year) carry the home department as their title and are cross-listing evidence for stage 2. No truncated ("...") titles.

## Open years
No year is open. 2020H1 is a PARTIAL roster (`listing_gaps` key 2020).

## Gap pass (2026-12-10, owner: no accepted gaps)
Open before: 2020H1. After: PARTIAL (coverage check below); nothing UNRESOLVED.
- Step 1: prefix CDX (collapse=urlkey) of `cs.ucsb.edu/` for 2020-01..06 returned 172 URLs and none under /people except three person pages (/people/faculty/feng, /petzold, /people/graduate/brennan, /people/mturk); no /people or /people/faculty index in any www/http/slash form.
- Step 2: the College of Engineering directory `engineering.ucsb.edu/people/directory` (Drupal 7 view, one alphabetical table of 257 faculty and staff, no pager, title cell names the department) has a 200 capture of 2020-04-08 (20200408072627). Rows whose title cell names Computer Science are the department's people: 46 (ladder faculty incl. joint titles, emeriti, lecturers). New format `ucsb_coe_directory` (fixture: 6 rows cut from that capture, contact cells removed, in `tests/test_ucsb_listing_formats.py`), new slot `CS faculty (College of Engineering directory)` limited to 2020H1, host `engineering.ucsb.edu` wayback-only.
  Scope note: cs.ucsb.edu/people lists 59-64 names per half (it adds the Affiliated Faculty table of people whose home department is elsewhere, about 15); the directory lists only people titled in Computer Science, so 2020H1 has 46 against 62 (2019H2) and 64 (2020H2). Coverage check: core CS faculty (Faculty table, no emeriti, affiliates, adjunct, visiting) present in both 2019H2 and 2020H2 = 40; the directory lists 36 (90.0%, below 95%, so PARTIAL). Missing: Chu, Gibou, Koc, R. Wang (joint appointments titled elsewhere), plus the affiliated-faculty table. Three directory names (Costanzo, H. Lin, Turk) are not core in the adjacent halves.
- Steps 3-5 not needed. (The UCSB General Catalog is a Coursedog JavaScript application, not archivable.)
- robots: `engineering.ucsb.edu` live robots.txt (2026-12-10): `User-agent: *`, Crawl-delay 10, no group names a Claude or anthropic crawler; archived robots.txt 20200215035046 identical in substance (`*`, Crawl-delay 10). Verdict: usable (D-0141); read through Wayback only.
- Chain `ucsb-gap-captures`: 32821307 (COMPLETED, `unplanned slot-halves: 0`), 32821308, 32821309 (afterany spares). `listing_rows.py ucsb` on an overlay tree: 1,312 rows, 103 distinct people.

## Owner questions
None.

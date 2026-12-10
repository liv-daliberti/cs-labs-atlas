# UC Santa Barbara: stage 1 PASS (2026-12-10)

`atlas stage-gate ucsb 0 1`: both pass, 1 department, 0 open roster years, 1 reviewed gap half-year (2020 H1). Scope is D-0135. Hosts are unchanged from stage 0 (no robots finding named our crawler; hosts.json untouched).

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
2020 H1 has no archived 200 capture of /people or /people/faculty (reason in the charter `listing_gaps`). 2020 H2 is complete, so no roster year is open.

## Owner questions
None.

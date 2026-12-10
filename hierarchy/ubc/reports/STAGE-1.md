# The University of British Columbia: stage 1 (sources and captures), 2026-12-10

Task UBC-S1-1210, branch agent/ubc-s1. Stage 1 only (no census, no stage 2). Gate `stage-gate ubc 0 1`: both PASS (run from the worktree with the reviewed manifest visible).

## Departments and slots (6)
| Dept | Coverage | Slot | URL eras (evidence) | Format |
|---|---|---|---|---|
| CS (Vancouver) | full | CS faculty | cs.ubc.ca/our-department/people/faculty 2016-2019 (link in 2016 homepage); cs.ubc.ca/people/faculty 2020- | `ubc_cs_any` = `ubc_cs_views_table` / `ubc_cs_contact_table` |
| ECE | affiliated | ECE faculty | ece.ubc.ca/faculty 2016 to 2021-06 (homepage link); ece.ubc.ca/people/faculty/ 2021-07- | `ubc_ece_any` = views table / TablePress |
| STAT | affiliated | STAT faculty | stat.ubc.ca/People/ 2016-2024 (homepage link); stat.ubc.ca/faculty 2025- | `ubc_stat_any` = PHP table (2016-17) / Drupal 7 directory (2018-24) / cards (2025-) |
| iSchool | affiliated | iSchool faculty | slais.ubc.ca/people/faculty/ 2016 to 2020-06; ischool.ubc.ca/people/faculty/ 2020-07 to 2022 (link in 2021 /people/ capture); ischool.ubc.ca/people/ 2023- | `ubc_ischool_any` = SLAIS tables / Profile CCT / profile cards |
| CMPS (Okanagan) | affiliated | CMPS people | cmps.ok.ubc.ca/about/contact/ 2019-07 to 2026-06 (link in 2021 science.ok.ubc.ca contact page) | `ubc_cmps_directory` |
| CSOK (Okanagan CS, new) | full | CSOK people | cs.ok.ubc.ca/about/contact/ from 2026-07: live roster only | `ubc_cmps_directory` |

Stage 0 corrections (checked against archived pages): Okanagan CMPS had its own site cmps.ok.ubc.ca; science.ok.ubc.ca/people/ is not a roster (301 to /about/contact-people/). In 2026 CMPS split into cs.ok.ubc.ca (Department of Computer Science, first archived 2026-07-19) and mps.ok.ubc.ca; cmps.ok.ubc.ca now redirects to mps.ok.ubc.ca. CSOK was added as a full department (coordinator-approved); CMPS stays affiliated for 2019-2026H1. The old iSchool name SLAIS was used until 2020. Hosts: cmps.ok (wayback-only, now redirects), cs.ok (live), slais (wayback-only); `school_hosts.py ubc`: 9 hosts, 0 inconsistent; robots on all new hosts have no AI-agent group.

## Formats and fixtures
Eleven formats `ubc_*` appended to tools/listing_formats.py; 12 fixture tests in tests/test_ubc_listing_formats.py cut from real captures (contact cells removed). No sampled page is paged. The 2024+ iSchool page carries adjunct, emeriti and visiting cards beside the full-time faculty; the parent div class is kept as `division`.

## Captures
Chain 32809495-32809500 (links 1-4 timed out at 59 min and resumed; link 5 completed, `plan_fetch --check`: 0 unplanned slot-halves). Live supplement: hierarchy/ubc/reviewed/live-listing-sources.json (CSOK people, 22 entries, page saved 2026-12-10).

## Rows (distinct people per department-year, listing_rows.py)
| Year | CS | ECE | STAT | iSchool | CMPS | CSOK |
|---|---|---|---|---|---|---|
| 2016 | 73 | 57 | 33 | 15 | - | - |
| 2017 | 92 | 55 | 34 | 12 | - | - |
| 2018 | 86 | 54 | 34 | 11 | - | - |
| 2019 | 93 | 57 | 38 | 15 | 61 | - |
| 2020 | 97 | 59 | 42 | 15 | 66 | - |
| 2021 | 104 | 110 | 41 | 16 | 81 | - |
| 2022 | 119 | 119 | 43 | 14 | 77 | - |
| 2023 | 125 | 112 | 42 | 19 | 82 | - |
| 2024 | 138 | 115 | 44 | 52 | 90 | - |
| 2025 | 155 | 120 | 51 | 53 | 83 | - |
| 2026 | 160 | 119 | 51 | 44 | 73 | 21 |

6638 rows, 0 entries without a quote (25 before: names printed with a middle initial or run-on credential were quoted without them; fixed in the formats). ECE doubles in 2021 because the TablePress page lists adjunct and affiliated members the old view omitted; CS and CMPS include adjunct/affiliated groups.

## Open half-years (recorded in the charter `listing_gaps`)
CS 2016 H2 and 2018 H2; STAT 2018 H2 and 2019 H1; iSchool 2018 H2 (no archived 200 capture of the era URL in the exact-URL index); ECE 2026 H2 (empty or challenged newest capture); CMPS 2016-2018, 2019 H1, 2020 H1 (no source: directory site first archived 2019-07) and 2026 H2 (split). Gate does not fail on these.

## New reviewed files
hierarchy/ubc/reviewed/live-listing-sources.json (new on this branch; tools run from main will not see it until landed).

## Owner questions
1. CSOK as a full department from 2026 (accepted). CSOK/CMPS census `home_units` regexes were not extended; "Computer Science" would also match Okanagan: settle at stage 2. Recommendation: add an Okanagan-specific home unit then.
2. CMPS 2016 to 2019 H1: no archived source. Recommendation: leave open.
3. iSchool 2024+ cards include adjuncts and non-academic professional titles. Recommendation: keep (stage 2 filters), as for CS adjuncts.

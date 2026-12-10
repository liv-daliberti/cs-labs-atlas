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

## Open half-years after the gap pass (2026-12-10, task UBC-S1GAP-1210; recorded in the charter `listing_gaps`)
Closed: CS 2016 H2 (people landing page cs.ubc.ca/our-department/people, capture 2016-07-30, new slot "CS people landing", format `ubc_cs_people_landing`: 76 distinct people vs 73 in 2016 H1 and 79 in 2017 H1; staff, postdoc and researcher tables dropped); ECE 2026 H2 (live page https://ece.ubc.ca/people/faculty/ read 2026-12-10 through the reviewed manifest, 119 entries; ece.ubc.ca robots: generic group plus Bytespider and SeekportBot only, none names our crawler, D-0141). Not applicable: CMPS 2026 H2 (dissolved by the 2026 split; computing continues as CSOK) and CSOK before 2026 H2 (department created by the split, cs.ok.ubc.ca first archived 2026-07-19).
UNRESOLVED (ladder steps 1-3 searched, step 5 needs the shared profile-evidence tool): CS 2018 H2; STAT 2018 H2 and 2019 H1; iSchool 2018 H2; CMPS 2016, 2017, 2018, 2019 H1, 2020 H1.
Searched, step 1/2: exact-URL CDX (discover_listings, 2026-12-10) for cs.ubc.ca/our-department/people/faculty (+www, slash), /our-department/people, /our-department/people/research, /our-department/people-directory (none), /our-department/people-directory/research-lab-contacts, cs.ubc.ca/people; stat.ubc.ca/people, /People, www variants, /research-areas; slais.ubc.ca/people/faculty, /people/, slais-ischool.sites.olt.ubc.ca/people/faculty/, ischool.ubc.ca/people/faculty; cmps.ok.ubc.ca/about/contact; cached CDX for the homepages and ok.ubc.ca 2016-2018. None has a 200 capture in the missing half-years. Step 3: the UBC Academic Calendar. Robots: vancouver.calendar.ubc.ca and okanagan.calendar.ubc.ca generic `*` group, Crawl-delay 10, no AI-crawler group (Lightpanda only); www.calendar.ubc.ca empty Disallow; live hosts serve only the current edition (the legacy tree= URLs 301 to it). Archived 2018/19 editions contain programme pages only (Vancouver: 3 pages under tree=12,215,410 in 2018, Computer Science one "Page last updated: May 7, 2018"; Okanagan: 11 pages, 4 fetched), no faculty lists. Step 4: no JSON feeds (Drupal/WordPress/PHP pages). Chain: 32818155 (links 2-3 cancelled, plan complete).

Tooling needs: (1) the profile-evidence tool for per-person pages in the unresolved half-years (cs.ubc.ca/people/<slug>, stat.ubc.ca/users/<slug>, slais.ubc.ca profiles, cmps.ok.ubc.ca/about/contact/<slug> for 2019 H2 onward only); the CMPS 2016-2018 pages do not exist in the archive. (2) A live-page manifest entry for ECE needs the overlay school tree (`CS_ATLAS_SCHOOLS_TREE` with `reviewed` pointing at this worktree) until landed.

## New reviewed files
hierarchy/ubc/reviewed/live-listing-sources.json (now also ECE 2026 H2, 119 entries, page saved 2026-12-10; new on this branch; tools run from main will not see it until landed).

## Owner questions
1. CSOK as a full department from 2026 (accepted). CSOK/CMPS census `home_units` regexes were not extended; "Computer Science" would also match Okanagan: settle at stage 2. Recommendation: add an Okanagan-specific home unit then.
2. CMPS 2016 to 2019 H1: no archived source. Recommendation: leave open.
3. iSchool 2024+ cards include adjuncts and non-academic professional titles. Recommendation: keep (stage 2 filters), as for CS adjuncts.

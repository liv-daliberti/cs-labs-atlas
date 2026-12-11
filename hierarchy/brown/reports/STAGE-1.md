# Brown University: stage 1 (sources and captures), 2026-12-10/11

Task BROWN-S1-1210, branch agent/brown-s1. Scope D-0135 and earlier. Stage 1 only (no census).

## Departments and slots
`[[departments]]` get slots; `[[affiliated_units]]` do not (there are none). CS is full coverage; APMA, DSI and ENGN are `coverage = "affiliated"` departments in the charter, so they got slots too.

| dept | slot | era | URL | format |
|---|---|---|---|---|
| CS | CS faculty | 2016-26 | cs.brown.edu/people/faculty/ | brown_cs_faculty_any (brown_cs_profile_list for the nested lists to about 2022, existing brown_cs_faculty for the id-bearing cards) |
| APMA | APMA faculty | to 20210421 | www.brown.edu/academics/applied-mathematics/people/faculty | brown_apma_any (brown_apma_old_table) |
| APMA | APMA faculty | from 20210422 | appliedmath.brown.edu/people/faculty | brown_apma_any (brown_people_faculty) |
| DSI | DSI people | to 20230530 | www.brown.edu/initiatives/data-science/people/affiliated-faculty | brown_dsi_any (brown_dsi_old_list) |
| DSI | DSI people | from 20230531 | dsi.brown.edu/about/people | brown_dsi_any |
| ENGN | Engineering faculty | to 20201021 | www.brown.edu/academics/engineering/people/faculty | brown_engn_any (brown_engn_old_table) |
| ENGN | Engineering faculty | from 20201022 | engineering.brown.edu/people/faculty | brown_engn_any |

Evidence for the eras: the 2016 and 2019 landing-page captures of /academics/applied-mathematics/people and /academics/engineering/people name the /people/faculty subpages; the DSI 2019 homepage names /people/affiliated-faculty and /people/dsi-team. datascience.brown.edu has no 200 capture of /people or its root (stage 0 charter host kept, no slot). Stage 0's claim "DSI people at dsi.brown.edu/about/people 2016-2026" was wrong before 2023: the page exists from 2023-05; the Initiative was announced 2016-10-25.
Formats and fixtures: tools/listing_formats.py (appended block `brown_*`), tests/test_brown_listing_formats.py (fixtures cut from real captures, contact lines stripped). No slot is paged.
Host added: www.brown.edu (wayback-only). Every live host has a probe URL (cs, appliedmath, dsi, engineering, vivo, repository.library); `school_hosts.py brown`: 8 hosts, 0 inconsistent. Charter `[repository]` and `[thesis]` sections added for gate 0 (Brown Digital Repository, kind none, robots allowed, Crawl-delay 30).

## Robots (D-0141)
Live robots allow cs, appliedmath, dsi, engineering, www.brown.edu (Crawl-delay 2) and repository.library (Crawl-delay 30); vivo.brown.edu robots.txt is a 404 page (no rules). Archived www.brown.edu/robots.txt, 2016-01-01, 2018-01-01 and 2020-01-02: groups `*` (and Googlebot-Image); none names Claude or Anthropic; no Disallow touches our URLs. bulletin.brown.edu live robots: `*` Disallow /archive/, /pdf/ (generic, so live reads barred, archived copies allowed per the coordinator's ruling of 2026-12-10).

## Captures
Chain 32823439 (TIMEOUT), 32823440 (TIMEOUT), 32823441 (TIMEOUT), 32823442 (COMPLETED), 32823443, 32823444 (COMPLETED); `plan_fetch.py brown --check`: 0 unplanned slot-halves. Plus 10 manual Wayback fetches (see below).

## Gap ladder (non-Wayback, then Wayback)
- Bulletin past editions live: barred. VIVO (robots: no rules): current titles only, no dated history, unusable. Live annual reports (DSI Highlights, FY21 report, ICERM): no per-department rosters.
- Archived Bulletin faculty lists (bulletin.brown.edu/archive/<edition>/faculty/, editions 2016-17, 2017-18, 2018-19, 2019-20, 2021-22; 5 fetches): a whole-university alphabetical list, each entry a name and its printed title. Recorded in hierarchy/brown/reviewed/dated-evidence.json (receipt capture_url + wayback_timestamp + sha256; date_text "<edition> University Bulletin"; an edition covers two half-years). Built by `/n/fs/resemble/homogenizing-science/scratch/onboard44-s1-1210/brown_build_ev.py`.
- Title-regex filters (case-insensitive, on the entry's printed title): CS `computer science`; APMA `applied math`; DSI `data science`; ENGN `\bengineering\b` (no track split: Biomedical or other titles containing "Engineering" are included).
- **Joint-appointment caveat:** a title names a department only for the printed (primary or joint) appointment. A person whose title names two departments counts under both; affiliated people whose title names only another department are missed; a regex can match an unrelated title (for example "Mathematics and Applied Mathematics"). Every Bulletin half is therefore PARTIAL, not a roster. Names per edition (CS/APMA/ENGN/DSI): 2016-17 51/54/119/0; 2017-18 56/57/122/0; 2018-19 52/61/132/2; 2019-20 52/55/122/3; 2021-22 62/49/117/4.
- Other fetches: ENGN electrical-engineering-faculty (2016-01-20, 2017-02-11) and electrical-and-computer-engineering-faculty (2019-01-24) track pages stored, not converted; engineering/gateway/faculty-and-staff (2018-11-26) link hub; cs.brown.edu/people/ (2021-09-28) landing page. Not fetched: DSI /people/dsi-team (two 2019 captures, probably staff).

## Open years (gate JSON on the overlay: roster_years_open 2, roster_years_partial 4)
- DSI 2016H2, 2017H1, 2017H2, 2018H1: UNRESOLVED (no roster page archived, no printed source). 2016H1: before the Initiative (announced 2016-10-25); founded_year not filled, founding proposal pending owner review: scratch/onboard44-s1-1210/brown_founding_proposal.json.
- PARTIAL from the Bulletin only: APMA 2016H2, 2017H2, 2018H1/H2, 2020H1; ENGN 2016H2, 2017H1/H2, 2018H1/H2, 2019H2, 2020H1; CS 2021H2; DSI 2018H2, 2020H1.
Reasons per half are in the charter's `listing_gaps`.

## Rows and people per year (rows/distinct names; trial build on the overlay, dated rows included)
- CS: 2016 167/93, 2017 226/104, 2018 235/105, 2019 230/98, 2020 179/96, 2021 124/95, 2022 191/99, 2023 133/69, 2024 139/77, 2025 138/72, 2026 193/71
- APMA: 2016 90/75, 2017 148/87, 2018 118/73, 2019 189/95, 2020 92/74, 2021 123/71, 2022 128/73, 2023 85/45, 2024 86/48, 2025 88/47, 2026 133/47
- DSI: 2018 2/2, 2019 95/51, 2020 63/63, 2021 155/80, 2022 162/84, 2023 192/90, 2024 259/148, 2025 353/173, 2026 586/176
- ENGN: 2016 250/214, 2017 241/142, 2018 254/148, 2019 373/229, 2020 238/204, 2021 367/215, 2022 381/217, 2023 282/147, 2024 313/164, 2025 344/186, 2026 577/203
`listing_rows` reported 4 entries without a quote (dropped).

## New reviewed files
hierarchy/brown/reviewed/dated-evidence.json.

## Owner questions
1. DSI founding (2016-10-25): review the proposal (founded_year stays empty until the owner fills it).
2. Accept Bulletin-derived halves as PARTIAL (joint-appointment caveat above). Recommendation: accept as PARTIAL and do not claim complete rosters.

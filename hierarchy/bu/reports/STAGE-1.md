# Boston University (bu) stage 1 - 2026-12-10 (claude-bu-s1-1210, task BU-S1-1210)

## Departments and slots
Computer Science (full, slot "CS faculty", format `bu_profile_list`) and the Faculty of Computing & Data Sciences (full, slot "CDS faculty", format `bu_cds_any`).
ECE, MET and Hariri stay `[[affiliated_units]]` (stage 2). The CDS faculty-staff-directory (2025-, `?num=N` pager, 128 results incl. staff/students/fellows) is not a slot; owner accepted dropping it.

## URL eras, evidence and formats (Wayback exact-URL CDX, 2026-12-10)
| slot | era | URL | evidence | format |
|---|---|---|---|---|
| CS | 2016-2025-03 | www.bu.edu/cs/people/faculty/ | linked in the 2016 capture nav; 73 captures 20160106-20250209, none 2023H2 | bu_profile_list |
| CS | 2025-04- | www.bu.edu/cs/about/people/faculty/ | 8 captures 20250407-20261104 | bu_profile_list |
| CDS | 2020 | www.bu.edu/cds-faculty/founding-members/ | linked from the 2020-05 homepage; names only | bu_cds_founders |
| CDS | 2021-2022-10 | www.bu.edu/cds-faculty/people/faculty/ | linked from the 2021-06 homepage; captures 2021-02..2021-11 | bu_profile_list |
| CDS | 2022-11- | www.bu.edu/cds-faculty/culture-community/faculty/ | linked in the 2023-03 page; 15 captures 20221128-20261118 | bu_profile_list |
Stage 0 claims corrected: cs.bu.edu/people/faculty/ has no 200 capture and cs.bu.edu only redirects to www.bu.edu/cs/; the CS roster was at /cs/people/faculty/ from 2016, not /cs/about/ ("2020+"); CDS's first archived page is 2020-04-22 ("founded 2019" not evidenced).
Fixtures: tests/test_bu_listing_formats.py (8 tests, 8 real captures). No paged slots.

## Chain
Jobs 32810452-32810457 (bu-chain.txt). Link 1 timed out at 59 min and resumed; link 2 finished in 32 min with 0 unplanned slot-halves; later links no-ops. `plan_fetch --check`: 0 unplanned. No unusable captures, no `paged_listing`.

## Rows (listing_rows: 1949 rows; 115 distinct CS people, 77 CDS)
Distinct people per year, CS: 2016 40, 2017 54, 2018 51, 2019 59, 2020 65, 2021 72, 2022 73, 2023 72, 2024 88, 2025 87, 2026 90 (all groups, incl. Affiliated Faculty, Lecturers, Adjunct, Emeritus from 2025).
CDS: 2020 30 (founding members, names only), 2021 41, 2022 46, 2023 47, 2024 60, 2025 66, 2026 69.

## Open years: gap-closing pass 2026-12-10 (owner: no accepted gaps; branch agent/bu-s1gap, task BU-S1GAP-1210)
Before: CS 2023H2; CDS 2016-2019, 2020H2, 2022H1, 2023H2 (gate: reviewed_gap_years 8, roster_years_open 4). After: nothing could be closed from the sources the ladder allows; the charter's `listing_gaps` now record each half-year as NOT APPLICABLE (CDS 2016-2019, with citations) or UNRESOLVED (CS 2023H2, CDS 2020H2, 2022H1, 2023H2) with the ladder log. Gate counts are unchanged (8 entries; the gate does not read the not-applicable wording, so roster_years_open stays 4 for CDS 2016-2019).

CDS 2016-2019, not applicable (founding evidence): BU Today 2019-06-25 "BU Establishing New Data Sciences Faculty Unit" (www.bu.edu/articles/2019/data-science-faculty; also www.bu.edu/cs/2019/06/25/...): President and Provost would propose the Faculty of Computing & Data Sciences to the Trustees; a Task Force to Envision Data Sciences recommended it. BU Today 2019-09-30 (www.bu.edu/articles/2019/data-sciences-center-approval/): the Trustees approved it on 2019-09-20, to be led by a new associate provost. Provost's office 2020-01-31: advisory committees appointed to help form it (www.bu.edu/provost/2020/01/31/...). First archived site 2020-04-22. No predecessor with its own faculty was found: the Hariri Institute is a separate centre (stays HIC), and the 2019 articles do not name it a predecessor. 2019 is the approval year (no members, no site), so it is also not applicable; recommend the owner confirm that reading.

Source ladder log, per half-year (Wayback exact-URL CDX, any status, 2020-2024; the CDX key ignores scheme and www, so http/https/www/bare variants are one query):
- CS 2023H2. Step 1: /cs/people/faculty (with/without slash) 2023-03-07 then 2024-01-03; /cs/people-2/faculty/ one 2023-03-07 revisit record; cs.bu.edu only redirects. Step 2: /cs/people/faculty-leadership/ 2023-11-29 (200, fetched) lists 9 leadership names (Matta, Ene, Papadakis-Kanaris, Sullivan, Erdos, Whiting, Drori, Gaboardi, Betke), all 9 also on the 2023H1 roster (72) and 2024H1 roster (84): a 9-person partial, not a roster (not written into the rows); /cs/people/department-staff/ is staff. Step 3: see Bulletin below. Step 4: no JSON. Further step 2 (coordinator follow-up): /cs/ homepage 2023-09..12 (headings and news only), /cs/research/ no 2023H2 capture, Hariri /hic/people-2/directory/, /hic/our-people/, /hic/field/hariri-faculty-affiliate/ no capture 2020-07..2024-01; the CDS faculty page has no 2023H2 capture (neighbours 47 and 52 people). Step 5: profile evidence pending (www.bu.edu/cs/profiles/<slug>/ dated 2023H2).
- CDS 2020H2. /founding-members/ 200 on 2020-05-26/28 and 2020-06-20 only (404 by 2024); /people/ 2020-05-28, 2020-06-20 then 2021-02; /people/faculty/ first 2021-02-01; /cds-faculty/faculty/ and /cds/faculty/ never captured. 2020H2 pages: homepage 2020-07-22, news posts, PhD page, faculty positions, newsletter; none lists faculty. /cds-faculty/about-us/ no 200 capture 2020-07..2024-01 (one 302); Hariri pages none; BU Today 2021-01-11 (Krzysztof Onak, first full-time CDS hire) is 2021H1. Step 5: profile evidence pending (cds-faculty/profile/<slug>/).
- CDS 2022H1. /people/faculty/ 2021-02..2021-11-29, nothing until 2024 301s; /culture-community/faculty/ from 2022-11-28; hubs /people/ (2022-06-30) and /culture-community/ (from 2022-09-27) list no faculty. Step 5: profile evidence pending.
- CDS 2023H2. /culture-community/faculty/ 2023-03-23 and 2024-01-19, none between; /faculty/core/ none; the /culture-community/ hub of 2023-09-28 (fetched) has no profile list; /cds-faculty/category/news/announcement/ (2023-12-08) is a news index. Step 3 partial: BU Today 2023-09-15 "BU Faculty of Computing & Data Sciences Grows by Four" names Peterson, Pacchiano, Zhang and Wobbes, all on the 2024H1 roster (52) and not on 2023H1 (47); candidate for the dated-evidence manifest (adds 4 names to 2023H2). Step 5: profile evidence pending.
- Step 4 (JSON): exact/prefix CDX of /cds-faculty/wp-json/wp/v2/profile 2020-07..2024-01 returns 0 captures; only the wp-json root (2020-11-01) is archived. The CDS directory is server-rendered WordPress, not script-filled.
- Bulletin (step 3). The BU Bulletin is www.bu.edu/academics/bulletin/ (bulletin.bu.edu does not exist); archive index www.bu.edu/academics/bulletin/archive/ lists editions per academic year (CAS 2010/11-2025/26, CDS 2021/22-2025/26) at www.bu.edu/academics/archive/YYYY-YYYY/{cas,cds}/, so the edition year is in the URL (no dating tool needed). But the current CAS Computer Science program page has headings Computer Science / Related Programs / Related Bulletin Pages / Beyond the Bulletin only: no faculty by rank, no edition text, and the bulletin's faculty URLs are policy pages. The live www.bu.edu/robots.txt has `User-agent: *` `Disallow: /academics/archive/`, so the archive paths were not read live and Wayback copies were not pursued (the current structure carries no faculty lists).

Robots (D-0141), www.bu.edu live 2026-12-10: the file has a group naming ClaudeBot (with GPTBot, CCBot, Bytespider, Applebot, Amazonbot and others), added 2026-06-11, whose rules are `Disallow: /*/calendar/`, `/*/events/`, `/phpbin/calendar/` and `Crawl-delay: 15`. It names our crawler but its disallows match none of the roster, profile or hub paths used here; Crawl-delay 15 binds (the kit throttles per host). No other new host. bulletin.bu.edu: no DNS. Wayback was used only for pages 2020-2024 of www.bu.edu; the archived www.bu.edu/robots.txt of 2023-08-28 (Wayback 20230828202314) names no Claude or anthropic crawler (D-0141); the ClaudeBot group is a 2026 addition.

## Second gap pass 2026-12-10 (task BU-S1GAP2-1210, branch agent/bu-s1gap2)
Before: roster_years_open 4 (CDS 2016-2019, not applicable, pending owner review; no founded_year set); CS 2023H2, CDS 2020H2, 2022H1, 2023H2 UNRESOLVED (profile evidence pending). After: roster_years_open 4 (the same CDS 2016-2019), roster_years_partial 0 (each year has another ok half); `profile_evidence_halves`: CS 2023H2 partial 19 of 88, CDS 2022H1 partial 11 of 52, CDS 2023H2 partial 5 of 53; CDS 2020H2 profile evidence found 0 of 37 (nocapture); `dated_evidence_halves`: CDS 2023H2 partial news_announcement (4 names).
- Dated evidence (step 3): hierarchy/bu/reviewed/dated-evidence.json, BU Today 2023-09-15 "BU Faculty of Computing & Data Sciences Grows by Four" (live fetch, sha256 54c8a153c8a9..., fetched 2026-12-10T22:52:16, date_text "September 15, 2023"): Joshua Peterson, Aldo Pacchiano, Jack Zhang (tenure-track assistant professors), Lisa Wobbes (clinical assistant professor); quote = the photo caption naming all four. 4 names for CDS 2023H2, partial.
- Profile evidence (step 5): `[departments.profile_evidence]` for CS (2023H2) and CDS (2020H2, 2022H1, 2023H2), format `bu_profile_single` (tools/profile_formats.py, fixtures tests/test_bu_profile_format.py cut from the live CDS profile page and the archived CS template: h1.page-title plus h2.profile-single-title or h2.profile-title), links from the adjacent rosters' own profile URLs. Robots (D-0141): www.bu.edu live, latest archived (20261112165606) and archived 2023 (20231001172724) read: no group disallows these paths (the ClaudeBot group disallows only calendar/event paths); Crawl-delay 15 honoured. Per-person exact-URL CDX plus the in-half capture.
- Per half (people on adjacent rosters: found / no 200 capture in the half / not requested before the budget ended): CS 2023H2 19 / 69 / 0; CDS 2022H1 11 / 17 / 26; CDS 2023H2 5 / 21 / 28 (+4 dated names); CDS 2020H2 0 / 20 (+1 no link) / 19. The Wayback shared slot answered about 17 requests per hour, so the 150-request budget ended with the CDS halves unfinished (about 160 web.archive.org requests in all: 122 CDX plus 39 captures, plus robots). A further run resumes from the stored plan (`tools/profile_evidence.py bu --dept CDS`).
- Format fix: `bu_cds_founders` now returns `quote_parts=[name, 'Founding Members']`; on current main the 2020H1 founders capture was reported unusable ('no faculty entries have complete source quotes') because the heading precedes the list. With it CDS 2020H1 is ok again (30 names).
- Still UNRESOLVED: CS 2023H2 beyond 19 of 88; CDS 2020H2 (0 of 37, 16 untried); CDS 2022H1 beyond 11 of 52; CDS 2023H2 beyond 9 names. CDS 2016-2019 stays "pre-founding, pending owner review" (founded_year not set; evidence in listing_gaps).

## Tooling needs
1. (done in second pass) per-person profile evidence for CS 2023H2 and CDS 2020H2, 2022H1, 2023H2.
2. The gate does not understand "not applicable" for pre-founding years until the owner approves founded_year (roster_years_open stays 4 for CDS).
3. profile_evidence.py asks one CDX query per person (the prefix grouping did not apply to /cs/profiles/<slug>/ URLs), doubling the requests per person.

## Gate
`bin/atlas stage-gate bu 0 1`: stage 0 pass, stage 1 pass (2 departments, 8 reviewed gap years; re-run 2026-12-10 after the gap pass, no overlay tree needed because no reviewed file changed).

## New reviewed files
None; no live supplement or rendered roster.

## Owner questions
1. CDS 2020 founding-members titles: the page has none; rows carry the page heading "Founding Members" as title (membership evidence only; stage 2 decides rank). Accepted.
2. CDS faculty include members of 23 other departments (title lines like "Professor of Mathematics & Statistics"); stage 2 may want a home-unit filter for CDS-only people. Recommendation: use the CDS slot as the unit-level source and let the CS-related rule place them.

# MBZUAI stage 1 (sources and captures)

Gate: `stage-gate mbzuai 0 1` PASS (stage 1: 7 departments, 0 open, 68 reviewed gap years).

## Departments and slots
Seven `[[departments]]` (ML, CV, NLP, ROB, CS, SDS, CB), each with one slot `<CODE> faculty` (kind main) on
`mbzuai.ac.ae/study/faculty-directory/`, 2022-2026. Host `mbzuai.ac.ae` is Wayback-only (robots.txt HTTP 403 to the fetcher, no AI-crawler group, D-0141).

## URL eras and formats (fixtures cut from real captures, `tests/test_mbzuai_listing_formats.py`)
| era | captures | roster location | format |
|---|---|---|---|
| 2022-08 to 2025-12 | 2022-11-08, 2023-03-07, 2024-03-24, 2024-08-29, 2025-02/04/10 (stored) | inline script `sourceData[i] = {faculty_name, faculty_position, faculty_bio, faculty_department}`; department one slug (2022-24) or a slug list (2025) | `mbzuai_dir_<code>` |
| 2026 | 2026-03-11 (stored), 2026-06-10 | server-rendered `div[data-faculty-card]` with `data-depts` | same formats |
The script text is not page text, so script entries carry `quote_raw`, the literal source span from name to position (no contact data, no images).
Slugs: `computer-science-ar-2`, `computer-vision-ar` (Arabic-site duplicates) are folded into CS and CV; `human-computer-interaction` (2024-25, 2-3 people) is not a charter department (owner: not added).
`new-joiners` and `undergraduate-faculty` in `data-depts` are pseudo-groups and ignored.

## Chain
32811925-32811930 (link 1 did all the work; 0 unplanned slot-halves). 11 captures stored, all HTTP 200; no false reCAPTCHA challenge hit (the 2020 `/study` homepage capture matched in discovery only).

## Rows: distinct people per half-year
| dept | 2022H2 | 2023H1 | 2024H1 | 2024H2 | 2025H1 | 2025H2 | 2026H1 |
|---|---|---|---|---|---|---|---|
| ML | 20 | 25 | 26 | 27 | 23 | 31 | 32 |
| CV | 15 | 13 | 15 | 15 | 17 | 18 | 19 |
| NLP | unusable (4) | 9 | 13 | 17 | 16 | 17 | 18 |
| ROB | - | - | unusable (2) | 5 | 6 | 8 | 9 |
| CS | - | - | - | 6 | 8 | 13 | 12 |
| SDS | - | - | - | - | unusable (2) | 5 | 9 |
| CB | - | - | - | unusable (1) | 5 | 8 | 12 |
492 rows, 118 before the `quote_raw` fix (script-era entries had no quote). People: ML 44, CV 24, NLP 22, CS 17, CB 13, ROB 11, SDS 9.

## Open years (charter `listing_gaps`, no waivers)
- 2016 to 2022H1: no department structure archived. The directory with department tags is first archived 2022-08-12; `/study` captures 2019-12 to 2022-05 hold only a partial "Faculty Profiles" showcase (about 14 people, no department).
- 2023H2: the directory has no capture between 2023-06-06 and 2024-03-16.
- ROB begins 2024H2, CS 2024H2, CB 2025H1, SDS 2025H2 (earlier halves: department not in the directory; founding date unproven).
- Unusable (fewer than 5 entries, genuine, not challenges): NLP 2022H2 (4), ROB 2024H1 (2), CB 2024H2 (1), SDS 2025H1 (2).
- 2026H2: no capture yet.
- Department pages `/research/department/{machine-learning,computer-vision,natural-language-processing}-department/` (2022-08 to 2024-12) not used: ML page lists 2 people in 2022, 27 in 2024; the directory is the better source.

## Notes for stage 2
- CB 2026 (12 distinct in rows; 26 cards in the 2026-06 page) is labelled "Biological and Life Sciences Division" in the site filter: a division, not a department.
- `title_match` mis-ranking check: people whose title names no department (leadership, chairs: Xing "President and University Professor", Jordan "Laureate Professor and Honorary Program Director", Liu "Affiliated Associate Professor") keep rank `ladder` through the rank rules; the department comes from the page's own slug, so they stay in the slot. Visiting, adjunct, teaching, research titles rank as such. Eric Xing's 2025 slug is the Arabic CS duplicate, so he appears under CS in 2025 and ML in 2023: a page quirk, stage 2 merges by person.
- Joint appointments appear in both departments (e.g. Steve Liu in CS and ML, 2025).
- HCI people stay outside the slots; stage 2's CS-related rule may place them.

## Owner questions
None new (earlier recommendations accepted 2026-12-10).

## Gap pass 2026-12-10 (owner: close year gaps, no accepted gaps)
Branch agent/mbzuai-s1gap. Overlay tree scratch/onboard44-s1-1210/mbzuaigap_tree (shared data untouched). Chain 32821879, 32821880, 32821881 (replan of the four small-department halves).

### 1. Years before a unit existed: founding proposals (NOT owner-reviewed; founded_year deliberately not set in the charter)
Machine-readable: scratch/onboard44-s1-1210/mbzuaigap_founding_proposal.json (receipts are capture_url + wayback_timestamp + sha256 of the stored Wayback body).
| unit | proposed | evidence (official, dated on the page) |
|---|---|---|
| ML, CV | 2020 (alternative 2021) | first faculty list on /study archived 2020-05-29 (11 people); the 2019-12-17 capture of the same page lists programmes and no faculty; first cohort enrolled in the ML and CV programmes 2021-01-12 (news, first 200 capture 2026-02-02); ML department chair label first on the page 2021-03-05, CV label 2021-09-24 |
| NLP | 2022 (2022-03-08) | news "NLP dream team on the agenda": Baldwin acting chair of "its new NLP Department" (the 2019-12 and 2020-05 /study pages list NLP programmes "Starting 2021") |
| ROB, CS | 2023 (2023-08-03), alternative 2024 | news release "has established two new departments ... robotics and computer science"; says they will host NEW faculty; first people listed ROB 2024H1, CS 2024H2 |
| SDS | 2024 (2024-04-02) | provost news: "establishment of three new academic departments namely robotics, computer science, and statistics and data science" and "leading the development of a new department in statistics and data science"; first people listed 2025H1 |
| CB | 2024 | no announcement archived; the 2024-08-29 directory capture lists Computational Biology as a department filter, the 2024-03-16 capture does not |
2016-2018 (before the 2019 announcement and the 2020 licence) are not applicable for every unit. Gate caveat: `stage_gate.unit_founding_year` reads only the `live` table (HTTP 200 HTML, url + sha256, quote containing the year). mbzuai.ac.ae is Wayback-only, so none of these receipts can pass it; ML, CV and CB quotes carry no printed year (the year is the capture date).

### 2. Real gaps (the unit existed)
- 2020H1-2022H1 (ML, CV; NLP 2022H1): `/study` "Faculty Profiles" showcase, partial. New reviewed `hierarchy/mbzuai/reviewed/dated-evidence.json` (Wayback receipts, verbatim quotes; format of the unlanded agent/profile-evidence branch, verified there: 79 dated rows, `dated_evidence_halves` listed, gate pass; inert on current main). Counts (people of the page's 11-32 listed): ML 1, 2, 3, 5, 11 and CV 7, 7, 8, 10, 14 for 2020H1, 2020H2, 2021H1, 2021H2, 2022H1; NLP 2 in 2022H1. 2020-2021H1 people are attributed to a department by their 2022 labels (source_kind study_showcase_later_dept); labels on the page itself from 2021-03-05 (ML) and 2021-09-24 (CV).
- 2022H2 NLP (4 people), ROB 2024H1 (2), CB 2024H2 (1), SDS 2025H1 (3): were "unusable" under the 5-entry shell guard; slots now carry `min_entries = 1` and the halves are rosters (replanned, chain above).
- 2023H2 (ML, CV, NLP, ROB, CS): UNRESOLVED. The directory has no 200 capture 2023-06-07..2024-02-11; no variant URL; /research/department pages only 2023-06-06 and 2024-03-19; the 2023-09-25 /study capture is a programme page. Ladder log is in each unit's listing_gaps.
- 2024 CS H1 (department established 2023-08-03, first people 2024H2) and SDS 2024 (first people 2025H1): UNRESOLVED, or not applicable if the owner dates those units from their first listed people.
- 2026H2: directory moved to /academics/faculty-directory (Nuxt app, 141 people, 12 per page, client-side pager). Captures 2026-10-04, 2026-11-05, 2026-12-09 hold page 1 only. Page 1 of 2026-11-05 is in dated-evidence.json: ROB 2, CS 1, SDS 3, NLP 1, CB 1, CV 1, ML 0 (ML 2026H2 UNRESOLVED). Live reading barred: mbzuai.ac.ae/robots.txt answers HTTP 403 with a Cloudflare challenge page to the project UA (2026-12-10), so no live-listing-sources manifest.
- Not reachable: the division faculty pages (/research/divisions/*/faculty, not archived); per-person profile pages (tool not on main).

### 3. Robots verdicts (D-0141)
Live: mbzuai.ac.ae robots.txt = HTTP 403 challenge (unreachable): Wayback-only. Archived robots.txt read for 2019-12-24, 2021-03-12, 2022-08-03 (User-agent * disallows only /application/* and /tools), 2024-12-21 and 2026-05-01 (Yoast block: /wp-admin/ etc.). None names ClaudeBot, anthropic-ai, Claude-Web or any AI crawler. No new host was used (all pages are on mbzuai.ac.ae, already a charter host).

### 4. Gate
`stage-gate mbzuai 0 1`: pass on main tools (reviewed_gap_years 65). On agent/profile-evidence tools the dated halves are counted partial.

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

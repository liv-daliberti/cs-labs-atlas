# Max Planck Society, computing institutes (mpg), stage 1: sources and captures

**Gate (2026-12-03, coordinator claude-uiuc-1201): `atlas stage-gate mpg 1` PASS, 4 departments, 0 open.**
`listing_rows.py mpg`: 1,685 rows; people MPI-INF 77, MPI-SWS 46, MPI-SP 15, MPI-IS 10 (directors only).
MPI-IS roster (D-0107): is.mpg.de stays `none` (robots names ClaudeBot/anthropic-ai). Sources are official Max Planck pages:
www.cis.mpg.de/is/ (computing directors, 2016-2026; 19 captures), www.mpg.de/1342929 (Tübingen) and www.mpg.de/154324 (Stuttgart)
institute pages (Directors block, 2020-10 onward; 23 captures). Directors only: MPI-IS research-group leaders enter at stage 2 from DBLP
affiliation notes and OpenAlex. Stuttgart materials directors are named only from 2020-10 (mpg.de) and on cis from 2024.
Open years (recorded listing_gaps, not waived): MPI-SWS 2016-2017, MPI-SP 2016-2019 (founded 2019).

Date: 2026-12-02. Branch `agent/mpg-onboard` (not landed).

## Slots and URL eras
| Dept | Slot | URL (Wayback key) | Format | Captured half-years | People (distinct, 2016-2026) |
|---|---|---|---|---|---|
| MPI-INF | Departments | www.mpi-inf.mpg.de/departments | `mpg_inf_departments_any` (2016-2021 `div.department_overview` era, 2022+ `div.department-header` era) | 21 (2016H1-2026H2; 2018H1 not archived) | 77 |
| MPI-SWS | SWS people | www.mpi-sws.org/people/ (from 2018) | `mpg_sws_people_cards` | 18 (2018H1-2026H2) | 46 |
| MPI-SP | SP faculty | www.mpi-sp.org/4245/faculty (from 2019) | `mpg_sp_faculty_bios` (floor 2) | 13 (2020H2-2026H2) | 15 |
| MPI-IS | none | is.mpg.de | n/a | 0 | 0 |

Rows: 1,522 (every row has a verbatim quote). Captures: Slurm chain 32699237-32699243 (complete in link 1, 22 min) and 32701403 (SP recapture after the floor change). Formats and fixture tests: `tests/test_mpg_listing_formats.py` (6 tests, fixtures trimmed from real captures).

## Roster and what each page prints
- INF: the departments page prints each director ("D1 Algorithms and Complexity Prof. Dr. Kurt Mehlhorn") and research-group leaders in a table. The role is not printed as a word, so director/leader is carried in `division`; the row title is the department/group heading. 2016 shows the deceased founding member Ganzinger as "AG2 Programming Logics".
- SWS: cards under Faculty / Research Group Leaders / Affiliated Faculty (/ Faculty Emeriti from ~2025). No titles on cards: the section heading is the title. Former members list is undated and skipped.
- SP: bios, first sentence is the title ("is a founding director of MPI-SP").

## Coverage and gaps (no waivers)
- MPI-INF: full, no open year.
- MPI-SWS: 2016, 2017 open (`listing_gaps`: first 200 capture of /people/ is 2018-06-05; exact-URL CDX of people/, people.html, people/faculty(/), people/index.html, faculty/ all empty).
- MPI-SP: 2016-2019 open (institute founded 2019; first archived page 2019-11-02; first faculty page 2020-08).
- MPI-IS: all 11 years open and **no roster source**: its site (is.mpg.de) opts out ClaudeBot/anthropic-ai in robots.txt and serves a bot challenge, so neither live nor Wayback copies are used. Gate 1 fails on this department only ("a department needs at least one source"). Owner decision needed (see report).

## Gate
`atlas stage-gate mpg 1`: fail, one item: MPI-IS has no roster source. `roster_years_open` 17 (11 MPI-IS, 2 SWS, 4 SP).

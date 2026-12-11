# Virginia Tech stage 4 (appointment periods)

This file records the stage-4 source ladder. The earlier precheck is in `STAGE-4-PRECHECK.md`.

## Source ladder (D-0143, 2026-12-11)

Gate 4 (run on this worktree's reviewed files with the D-0149 gate, `agent/s4-gate-partial`): **31 open PIs before, 4 after**.
The gaps were five calendar years (2017, 2019, 2020, 2024, 2025) across 11 departments, so they were worked per department-year.
Calendar-year rule used throughout: an academic-year edition "YYYY-YY" proves the calendar year YYYY, the rule the earlier stage-4 catalog proofs already use (1718 = 2017, 1819 = 2018, 1920 = 2019).

| Department-year | Ladder step | Source | Closed |
| --- | --- | --- | --- |
| 2017, 2019, 2020 (ECE, Statistics, ISE, Math, CEE) | 3, dated catalog | Registrar undergraduate catalog faculty directories 2017-18, 2019-20 and 2020-21 (`undergradcatalog.registrar.vt.edu/1718/`, `/1920/`, `/2021/faculty.html`). 2020-21 was stored by the kit on 2026-12-11; the 2017-18 and 2019-20 pages were already stored. | 44 PI-years (26 PIs) of 2017/2019/2020 entries ("SURNAME, Given (year), rank of Department") |
| 2024 (ECE) | 3, dated annual report | Bradley ECE 2024 Annual Report, "ECE Faculty" roster (pp. 62-64): full name, rank, degree school | 12 PIs |
| 2025 (ECE) | 3, dated annual report | Bradley ECE 2025 Annual Report, "Faculty, Instructors, & Researchers" roster (pp. 40-42) | 9 PIs |
| 2024, 2025 (Mathematics) | 2, same-year department page | Wayback `math.vt.edu/people/faculty.html` 2024-04-25 and 2025-03-11 ("Tao Lin, bio / Professor Tao Lin's ...") | Tao Lin |
| 2024, 2025 (ISE) | 2, same-year department page | Wayback `www.ise.vt.edu/people/faculty.html` 2024-09-20 and 2025-03-28 ("Xi Chen, bio / Associate Professor", under the Faculty heading) | Xi Chen |
| 2019 (ECE) | 3, dated annual report | Bradley ECE 2019 Annual Report, FACULTY roster ("Jia-Bin Huang, Assistant Professor") | Jia-Bin Huang 2019 only |

Step 1 (other copies of the roster URL): the ECE faculty page has Wayback captures for 2021-12, 2022-01, 2023-01, 2024-02, 2025-01 and 2026-01 only. The 2024 and 2025 captures are stored but list names with no rank, so they prove no title. Step 4 (archived JSON): nothing found. Step 5 (per-person): not repeated.
Identity: entries were matched on surname, given name or alias, and the PI's own department. Initial-only matches were accepted only where the printed given name appears in the PI's alias list (A. Lynn Abbott = Amos Lynn Abbott). Charles Clancy, Aloysius Beex and Michael Buehrer are printed with the given name the census aliases carry.

### PIs closed (27): a reviewed `periods` entry `override_period_ladder_vt_<name>`, start = first listing year, no end
A. Lynn Abbott, Binoy Ravindran, Haibo Zeng, Haining Wang, Jeffrey H. Reed, Jianhua Xuan, Michael S. Hsiao, Ming Jin, Ryan K. Williams, Jung-Min Park, Peter M. Athanas, Virgilio Centeno, Yue Joseph Wang, Allen B. MacKenzie, T. Charles Clancy, A. A. Louis Beex, R. Michael Buehrer, Montasir M. Abbas, John A. Burns, Yili Hong, Zhenyu James Kong, Hesham A. Rakha, Robert Hildebrand, Gretchen L. Matthews, Weijun Xie, Tao Lin, Xi Chen.
Every gap year of each has its own evidence item; each PI's `unproven_years` and `why_unproven` were removed and a `gap_ladder` records what closed each year.

### Still UNRESOLVED (4), proven years kept in `gap_year_evidence` (D-0149)
| PI | Open year | Proven now | Search summary |
| --- | --- | --- | --- |
| Angelos Stavrou | 2025 | 2024 (2024 annual report) | 2025 ECE annual report roster omits him; the 2025 Wayback faculty page has no rank; 2025-26 catalog is on catalog.vt.edu (robots status 202, not used) |
| Thinh T. Doan | 2025 | 2024 | same as Stavrou; also absent from the 2025 annual report roster (a possible departure, no dated statement found) |
| Yang Yi | 2025 | 2019, 2020 (catalogs), 2024 (annual report) | absent from the 2025 roster; the 2025 report names her only for a faculty fellowship and an NSF-programme role, with no title |
| Jia-Bin Huang | 2020 | 2019 (annual report) | not in the 2020-21 catalog directory; the 2020 ECE annual report is web-only (21 story pages read, no roster); BOV 2020-21 salary report host answers 302 to robots |

### Not reachable
- `bov.vt.edu` salary reports for 2017-18, 2019-20, 2020-21, 2024-25 and 2025-26: the stored robots answer is a 302, so the kit does not fetch them. Wayback copies were not tried.
- `catalog.vt.edu` (2024-25 onward): robots status 202; the 2024-25 undergraduate catalog PDF found in scratch lists ECE faculty by initials only.

New gate 4 counts: `{period: 87, contiguous_listings: 50, gap_unresolved: 4}`, open 4 (was 31).

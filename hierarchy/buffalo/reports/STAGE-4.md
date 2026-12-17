# Buffalo stage 4: appointment periods

## First pass (claude-s4-1217, 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated, deep. Gate 4: 3 open -> 3 (items changed).
- Extracted periods kept after reading the quotes: Xiaoyu Chen 2023, Le Wang 2007 (end 2016 removed: "2016 - present: Professor" is a promotion).
- Open: Barry Smith 2022-24 and Bakr Albahri 2025 UNRESOLVED; Samuel Abramovich has no listing year (D-0189).

## Searched-no-source sweep (claude-buffalo-sns-1217, 2026-12-17, D-0191)

No earlier ladder round existed for Buffalo, so nothing is markable (D-0191 needs 2 rounds).
- Bakr Albahri 2025: CLOSED. The stored CSE faculty-directory capture of 2025-02-13 (and the 03-15, 04-08, 05-15 copies) lists "Bakr Albahri, PhD ... Associate Professor of Teaching, Department of Computer Science and Engineering"; the first-pass gap tool searched another spelling. Period entry written (D-0143 kind department_roster_other_copy).
- Barry Smith 2022-24: OPEN, one round done. All stored adjunct/affiliated/emeriti/main CSE lists of 2022-2024 omit him; his profile URL and the Philosophy people pages have no archived 200 capture in those years. Next round: UB catalogs / annual reports.
- Samuel Abramovich: no listing year (D-0189), unchanged.

## SNS leftovers extra round (claude-sns2-1217, 2026-12-17, D-0191)

- Barry Smith 2022-24: CLOSED. The earlier round guessed Philosophy URLs on philosophy.buffalo.edu and artsci.buffalo.edu; the real Philosophy directory path is `www.buffalo.edu/cas/philosophy/faculty/faculty_directory/smith-b.html`, which has 200 captures in every year (27 in 2022-2025). One capture per gap year was read: 2022-07-05, 2023-05-08, 2024-05-27, each naming him "SUNY Distinguished Professor of Philosophy ... Department of Philosophy" (title with Julian Park Chair). Period 2016-open written with those three items (kind profile_capture, own page, D-0151). Live buffalo.edu is not fetched (robots answer 403); news releases are not needed.
- Gate 4: 2 open -> 1 (Samuel Abramovich, no listing year, D-0189).

## Period for the no-listing-year PI (claude-buffalo-sns-1218, 2026-12-18, D-0189, D-0195/6)

Gate 4: 1 open -> 0.
- Samuel Abramovich: period 2019-open, lower bound (rung 2, kind earliest_dated_official_profile). The stored undated CV has no rank-with-year statement (teaching lines from Fall 2013, no rank). His own GSE faculty profile, earliest Wayback copy 2019-08-17, names him Assistant Professor (Learning and Instruction, Information Science); no earlier 200 copy exists in the CDX list from 2012. His 2019-24 grants and the 2024 CV (Associate Professor) fit the span; end left open.

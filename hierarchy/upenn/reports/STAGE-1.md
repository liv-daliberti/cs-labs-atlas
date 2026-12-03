# University of Pennsylvania (upenn), stage 1: sources and captures

Date: 2026-12-02. Branch `agent/upenn-onboard` (not landed).

## Departments and eras
One full-coverage department, CIS (SEAS). ESE and Statistics and Data Science (Wharton) are affiliated units under D-0099 (stage-2 CS-related route); GRASP, Warren Center, PRECISE are discovery units. CIS has 5 listing slots (URL eras) and one listing group:
- 2016-01..2019-09 `www.cis.upenn.edu/about-people/index.php` (primary, research, practice faculty and lecturers) and `.../faculty-affil.php` (secondary, adjunct, emeritus), both format `upenn_about_people`; group "all faculty categories" requires both.
- 2019-10..2020-10 `www.seas.upenn.edu/directory/departments.php?departments=Computer%20and%20Information%20Science%20(CIS)` (`upenn_seas_directory_php`).
- 2020-11..2026-06 `directory.seas.upenn.edu/computer-and-information-science/` and 2026-07.. `directory.engineering.upenn.edu/...` (`upenn_seas_directory`, one page per department, no paging).
- The www.cis.upenn.edu /people/faculty/ and /faculty/ pages are captured only in 2026 and are not used. ESE old eras found for stage 2: `www.ese.upenn.edu/about-people/index.php` (2016-2019H1), the departments.php ESE query (2019-2020), the SEAS directory (2020-).

## Captures and rows
- Capture chain `upenn-captures` Slurm 32703876, 32703877 (links 1-2 completed the plan; `plan_fetch.py upenn --check` complete, 0 unplanned slot-halves); links 32703878-32703883 cancelled unused.
- `tools/listing_rows.py upenn`: 2,345 rows, 183 people; distinct names per year 2016 83, 2017 92, 2018 89, 2019 109, 2020 109, 2021 96, 2022 99, 2023 114, 2024 114, 2025 128, 2026 124 (the directory pages include cross-listed faculty of other departments). 0 truncated titles; no paged captures.
- Format entries equal page markers: 42/42 (2016 about-people), 97/97 and 114/114 (directory 2020, 2024), 92/92 (departments.php 2020).
- `bin/atlas stage-gate upenn 1`: **pass**, 0 open, `roster_years_open` 0, `listing_gaps` none.

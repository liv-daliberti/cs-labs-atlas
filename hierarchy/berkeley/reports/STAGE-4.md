# Berkeley stage 4 report

## Source ladder (D-0143, 2026-12-11)

Gate 4 before: 26 UNRESOLVED PIs (31 PI-years). After (worktree files): 0 open.

Step 1 (other copies / other pages already in the capture store, never read as listings):
- **2018, EECS Faculty and Staff Directory** (`https://www2.eecs.berkeley.edu/Directories/directory-nostudents.html`, memento 2018-11-03 06:07:44, sha256 157fab0d6026...). Dated 2018 department directory with a Status column. Closes 2018 for 22 PIs: Alon, Arcak, Bartlett, Brewer, Colella ("Professor in Residence"), Demmel, El Ghaoui, Harvey ("Emeritus"), Jordan, Keutzer, Klein, Lee, Liu, Maharbiz, Roychowdhury, Sangiovanni-Vincentelli, Sastry, Sinclair, Song, Trevisan, Wainwright, Zakhor. Quotes are the row's name and Status/Affil cells, joined with [...] where office/phone/email cells (omitted: contact data) lie between.
- **Keutzer 2019-2023**: the all-faculty list `Faculty/Lists/faculty.html` (not the CS/faculty slot the census read) names him "Professor Emeritus, Professor in the Graduate School" in captures 2019-09-19, 2020-09-30, 2021-04-17, 2022-04-12, 2023-03-20. 2018 also by his homepage capture of 2018-08-20 ("Professor Emeritus") plus the directory.
- Step 2, other department pages of 2018 for PIs not in the EECS directory: Gallant (neuroscience.berkeley.edu/faculty, 2018-01-12, "Professor of Psychology"), Sturmfels (math.berkeley.edu/people/faculty, 2018-10-29, "Professor"), Yu (statistics.berkeley.edu/people/faculty, 2018-03-16, "Professor"), Poolla (me.berkeley.edu/people/faculty, 2018-09-30, "Cadence Design Systems Distinguished Professor of Mechanical Engineering").
- Steps 3-4 (catalogs, JSON, new Wayback queries) were not needed; no new Wayback requests were made.

Store note: the directory, Gallant's 2018-01-12 page and the Keutzer 2019-2021/2022 lists are in schools/berkeley/raw/school-captures.sqlite; the 2018 math, statistics, ME, neuroscience (2018-10) captures and the 2023 list are in schools/berkeley/listings/raw/captures.sqlite (the listings store). sha256 values were checked in one of the two.

Each PI got a reviewed period `override_period_ladder_berkeley_<name>` (start = first listing year, end null, evidence one item per gap year) and a `gap_ladder` log; `unproven_years`/`why_unproven` removed.

Still UNRESOLVED: none.

# Duke stage 4 report

## 2026-12-17 add periods for PIs with no listing year (D-0189, D-0195, D-0196, D-0197, D-0198)

Task DUKE-S4ADD-1217, branch agent/duke-s4add (built from main c169e83b9). Gate 4 on this worktree: 17 open before (16 no-period PIs, Goetz gap 2023 and 2025) -> see the end of this section for the after count.

Periods written (reviewed `s4_addperiods_20261217`):

| PI | period | source |
|---|---|---|
| Marc A. Sommer | 2010- | own stored ORCID row, Professor, Duke (D-0195) |
| Sheng Luo | 2017- | own ORCID row, Associate Professor 2017 |
| David W. Johnston | 2013- | own ORCID row, Assistant Professor of the Practice 2013 (teaching basis, D-0198) |
| Mark L. Palmeri | 2007- | own ORCID row, Assistant Research Professor 2007 (research-track professor title) |
| Saša Pekeč | 1998- | own ORCID row, Distinguished Professor, Duke start 1998 |
| N. Bora Keskin | 2015- | own ORCID row, Assistant Professor 2015 |
| Steffen A. Bass | 2000- | own ORCID row, Assistant Professor 2000 (1998-99 Research Associate not counted) |
| Yehua Wei | 2013-2016, 2019- | own ORCID rows; Boston College 2016-2019 between them |
| Jing Cai | 2009-2017 | own ORCID rows; Hong Kong Polytechnic from 2017 |
| Jianfeng Lu | 2012- | Scholars@Duke profile, Assistant Professor in Mathematics 2012 |
| Guglielmo Scovazzi | 2012- | Scholars@Duke profile, Associate Professor 2012 |
| William Paul Segars | 2007- | Scholars@Duke profile, Assistant Professor in Radiology 2007 (2006 Instructor not counted) |
| Hongkai Zhao | 2020- | Scholars@Duke profile, Professor of Mathematics 2020 |
| Benjamin Alan Goldstein | 2020- | Scholars@Duke profile, Associate Professor in Pediatrics 2020 (lower bound) |
| Jeannette Song | 2003- | own CV on people.duke.edu, 'Professor with tenure, July 2003' |

Left open: Hilmar Lapp (census rank 'other', Director of Informatics; no faculty rank; `why_no_period` written).
Traps checked: no Duke Kunshan row used; rows of other employers (NYU, UT, Chicago, Michigan State, Boston College, UC Irvine, HKPolyU) never start a Duke period; a previous rank is part of the period, not all of it; emeritus rows none found.

Gap PI (same task): Stefan M Goetz, gaps 2023 and 2025, one ladder round logged in `gap_ladder`, not closed. 2023: the four stored ece.duke.edu/faculty captures of 2023 do not list him; the profile URL has no capture between 2022 and 2024-09-20. 2025: the stored 2025 ECE people captures of the page that holds his surname range do not list him, and the 2025-01-14 profile capture is a page-not-found body. Wayback CDX for the Psychiatry profile URL timed out in the shared queue (no result). Not marked searched_no_source in this report: the report shows one ladder round for these years, so D-0191 needs a second (suggested: psychiatry.duke.edu people list and Scholars@Duke news for 2023 and 2025).

Gate 4 after (this worktree): open = Goetz (gaps) and Hilmar Lapp (no faculty rank).

## Coordinator: Hilmar Lapp (claude-s4-1217, 2026-12-17, D-0198, D-0200)
Gate 4 before: 2 open. After: 1 (Goetz, gap years 2023 and 2025, needs a second ladder round). Lapp was admitted at stage 3 as Director of Informatics (census rank "other"). Under D-0200(1) his period covers that post: 2014-2025, from his own ORCID employment row (Duke University, Center for Genomic and Computational Biology, "Director of Informatics", start 2014-06, end 2025-09). The row was read from the stored copy `affiliationGroups.json` (sha256 07d3d0f8...), quoted with its roleTitle, startDate and endDate slices; orcid.org was not contacted.

## Last item: Stefan M Goetz gap years 2023 and 2025 (2026-12-17, D-0187, D-0151)

Closed by his own official Scholars@Duke academic-experience page, read live through the project kit (sha256 865b3e1b... in `schools/duke/raw/school-captures.sqlite`, table live): "Assistant Professor in Psychiatry and Behavioral Sciences · 2021 - Present" (and "Assistant Professor in Neurosurgery · 2020 - Present"). A dated span with a professor rank that explicitly runs to the present proves 2023 and 2025 (D-0151(1)); recorded as gap_year_evidence kind profile_career_span, and both years leave `unproven_years`. Nothing was marked searched_no_source.

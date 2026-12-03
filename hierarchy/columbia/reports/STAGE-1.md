# Columbia University: stage 1 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

1 departments have roster evidence. Parsed roster observations: 1,984; distinct printed names: 140. These are source observations, not admitted PI counts. 0 partial/uncovered department-years remain open under the 2026-11-17 correctness gate. No historical appointment or complete year is inferred from a current roster.

| Department | Roster evidence | Partial/uncovered years still open |
| --- | --- | --- |
| CS | yes | none |

Reviewed manifests: the existing archived roster pipeline.

All current receipts retain actual capture dates, original hashes and literal role quotes. Rendered rosters retain both the raw HTTP-200 original and settled DOM.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Columbia University (columbia), stage 1: sources and captures

Date: 2026-12-02. Branch `agent/columbia-onboard` (not landed). Gate: `atlas stage-gate columbia 1` **pass** (1 department, 0 reviewed gap years, `roster_years_open` 0).

## Departments and slots
- One computing department, CS (Fu Foundation School of Engineering and Applied Science). EE, IEOR, Statistics and the Data Science Institute are affiliated discovery units (D-0099, UCSD precedent): the stage-1 planner captures departments only, so their rosters enter at stage 2.
- Slots: `CS faculty` (www.cs.columbia.edu/people/faculty/, 2016-2026; the page holds the Faculty and the Emeritus/Former sections until 2024), `CS emeritus` (cs.columbia.edu/people/faculty-emeritus, from 2024-02, where the emeritus list moved), `CS affiliates` (www.cs.columbia.edu/people/affiliates/, kind courtesy).
- URL eras: the faculty URL is one era with two page layouts. `columbia_cs_table` (2016 to early 2017, table.listPersons) and `columbia_cs_wp_rows` (2017 onward, div.faculty-row), joined by `columbia_cs_any`; fixtures in tests/test_columbia_listing_formats.py cut from real stored captures (20160620, 20200617).
- Formats: all three slots are unpaged; no `is_paged` capture. Zero truncated ("...") titles.

## Captures and rows
- Chain: `col-captures` links 32703681 (TIMEOUT 59 min, resumed), 32703682, 32703683 (the round that completed `plan_fetch --check`); later links 32703685-32703688 cancelled unused. `plan_fetch.py columbia --check`: 0 unplanned slot-halves.
- `listing_rows.py columbia`: 1,984 rows, 140 people in CS (48 captures: 22 faculty, 26 affiliates/emeritus).
- People per year (distinct names), CS faculty: 2016 69, 2017 68, 2018 69, 2019 74, 2020 72, 2021 79, 2022 79, 2023 79, 2024 66, 2025 72, 2026 72. Affiliates 8 (2016) rising to 37 (2026). Emeritus 13-15 for 2024-2026.

## Open items (reported, not blocking)
- CS affiliates 2016 H1: no archived 200 capture (first capture 2016-11). Emeritus slot rows exist only from 2024; for 2016-2023 the emeritus section is inside the faculty page.
- 2024 faculty count (66) is lower than 2023 (79) because the emeritus list left the page (not a loss of faculty).
- The EE unit URL (www.ee.columbia.edu) has no archived 200 capture at any guessed URL; IEOR is ieor.columbia.edu/people/faculty (2016-2018) and /people (2023-); Statistics is stat.columbia.edu/department-directory/ (2016-2026). Stage 2 finds EE.
- The host probes read "challenge" for several columbia.edu sites because of a bare recaptcha script include (school_web.CHALLENGE); kept Wayback-only.

## Slurm
Snapshot extension 32702405 + 32702870 + merge 32702871 (stage 0); discovery/CDX jobs 32702122, 32702409, 32702514, 32702868, 32702983, 32702986, 32703291, 32703583; capture chain 32703681-32703683.

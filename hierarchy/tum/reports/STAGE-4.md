# TUM stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 4 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep tum` (task TUM-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: 3 periods from the PIs' own appointment statements (`faculty-periods.json`: Arndt Bode 1987, Jan Křetínský 2015,
  Ruben Mayer 2020). Křetínský's "2015 to 2021" range was not used as an end, because he is listed again in 2023 (the tool's `endNote`).
  No `faculty_end_moved` evidence. The 175 holds are PIs without an appointment statement on a stored page. All of them are settled by
  contiguous listings or by a period, so none needs action.
- gaps: dated Wayback captures of the department professor lists and the PIs' profile pages were checked for the listing-gap years.
  Rolf Witzmann's 2024 and 2025 were closed by captures of his TUM profile, which became a reviewed `periods` entry (start 2023, no end).
  Peter Hubwieser's 2018 was closed. `department-gap-years.json` records the INF list pages tried for 2024 and 2025.
- deep: Peter Hubwieser (2019–2021, 18 URLs) and Ernst Mayr (2018–2020, 19 URLs) were searched on homepages, profile-URL variants
  across URL eras and unit listings. No dated capture names them with a ladder title in those years. Both got reviewed `unproven_years`
  and `why_unproven` in `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - Wayback answered 503 often during this run. Every back-off recovered before its PI's result line, so no deep look was cut short.

**Gate 4: PASS** (159 contiguous listings, 7 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**For the owner:** Witzmann's TUM profile says "Professor im Ruhestand seit 01.10.2023" (retired), and the 2024 and 2025 captures are
the same profile page. The gap years are bridged the same way as his 2023 and 2026 listings. Stage 3 admitted him as a PI with that
listing, and this run did not revisit that.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/department-gap-years.json` (new),
`reviewed/census-overrides-school.json` (Witzmann `periods`; Hubwieser and Mayr `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/tum/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

## Source ladder (D-0143, 2026-12-10)

Gate 4 before: 2 UNRESOLVED PIs (Peter Hubwieser 2019-2021, Ernst Mayr 2018-2020). After: **1 UNRESOLVED** (counts: 159 contiguous, 8 period, 1 gap_unresolved).

**INF department-years 2018-2021 (both PIs).**
- Step 1: the INF professor list `www.in.tum.de/en/the-department/people-services/professors/` has 25 captures in 2018-2021 (2018-01-15 to 2021-01-22).
  Neither PI is on it; it links a "Retired Professors" sub-page and an affiliate-membership page. The old emeriti URL (`.../professorinnen-professoren/emeritiehemalige.html`) has 0 captures in 2018-2022.
- Step 2: TUM's central professor profiles `www.professoren.tum.de/en/<name>/` (reached from the profile URLs; the de slug for Mayr has 0 captures) are dated per capture.

**Closed: Peter Hubwieser (2018-2021).** Profile `professoren.tum.de/en/hubwieser-peter`: "Prof. Dr. Peter Hubwieser Professorship Didactics in Computer Science ... Department TUM School of Education / TUM Department of Informatics"
in captures of 2018-07-29, 2019-01-29 (also 2019-09-22) and 2020-01-14. The 2021-09-21 capture adds "Professor emeritus since April 1, 2021", so the chair ran to 31 March 2021; 2021 counts on that dated end.
Reviewed period `override_period_ladder_tum_peter_hubwieser` (start 2016, end open).

**Still UNRESOLVED: Ernst Mayr (2018, 2019, 2020).** His TUM profile (13 captures 2018-2022) says "Professor emeritus since 30.09.2015" (2018-08-04) and "October 1, 2015" (2019-08-07).
That is a dated statement that he had no active professorship in the gap years. Steps 3 (catalogs/annual reports) and 4 (JSON) were not productive: emeritus entries cannot prove an active year.
His 2016 "ladder" reading comes from the 2016 INF professor list; the owner may decide to treat him as retired from 2015.

## Retirement closes the period (D-0148, 2026-12-11)
The owner delegated the open TUM questions to the coordinator. Ruling D-0148: a dated retirement statement on TUM's own page
ends the period at that year, and later listings or profile pages do not prove an active year.
- **Ernst Mayr:** a reviewed period of 1993–2015. Source: his TUM profile (Wayback 2016-08-04) says "Mayr has held the Chair of
  Efficient Algorithms at TUM since 1993" and "Professor emeritus since 30.09.2015". His 2016+ listings are emeritus listings, so
  2018–2020 are not gaps. `unproven_years` was removed.
- **Peter Hubwieser:** the period ends in 2021 ("Professor emeritus since April 1, 2021", capture 2021-09-21).
- **Rolf Witzmann:** the period ends in 2023 ("Professor im Ruhestand seit 01.10.2023"). The 2024, 2025 and 2026 profile captures
  were dropped as evidence because they show a retired professor.

**Gate 4: PASS** (159 contiguous listings, 9 period, 0 open).

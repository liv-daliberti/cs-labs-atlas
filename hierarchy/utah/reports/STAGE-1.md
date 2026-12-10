# University of Utah (utah), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/utah-s1` (not landed). Gate: `atlas stage-gate utah 0 1` **pass** (stage 0 pass; stage 1: 1 department, 2 reviewed gap years, `roster_years_open` 0).

## Departments and slots
- One department: CS = Kahlert School of Computing (www.cs.utah.edu/people/faculty/). ECE, SCI, Math, BMI and ME are affiliated units and get no stage-1 slots (they enter at stage 2).
- One slot, `CS faculty (current, Kahlert School of Computing)`, unpaged (`is_paged` false on every capture).

## URL eras and formats
- The faculty URL never changed: exact-URL CDX (collapse=timestamp:6) gave 87 captures, 20161222 to 20261202. The page changed template three times at that URL.
- `utah_cs_table` (2016-2019, `<h8>` name inside table#people rows), `utah_cs_table2` (2020-2022, rebuilt table#info; name and title in one cell in some rows), `utah_cs_cards` (2023-2026, WordPress isotope cards `div.tmb`, name h2, title h4). The slot names the dispatch `utah_cs_any`.
- Fixtures cut from real stored captures (20161222, 20200807, 20220523, 20240602) in `tests/test_utah_listing_formats.py`; contact lines are never kept.
- The table-to-cards switch falls between 20220523 and 2023-03 (2022 captures parse as tables, 2023 as cards); no capture was unusable.
- Zero truncated ("...") titles.

## Captures and rows
- Chain `utah-captures`: 32806862, 32806863, 32806864, 32806865, 32806866, 32806867, all COMPLETED. The first link logged `utah unplanned slot-halves: 0`; `plan_fetch.py utah --check` passes.
- `listing_rows.py utah`: 1,727 rows, 156 distinct printed names in CS (20 captures).
- Distinct people per year: 2016 69, 2017 72, 2018 74, 2019 79, 2020 77, 2021 80, 2022 92, 2023 110, 2024 113, 2025 114, 2026 103.
- From 2023 the page lists adjuncts as name-only cards (34 rows per half in 2023, 37 in 2024-2025, 27 and 23 later) and one 2019H2 row has no title. Owner decision 2026-12-10: kept with empty titles, not ladder evidence. The 2022 to 2023 jump (92 to 110) is these cards plus new hires.

## Open items (reported, not blocking)
- 2016H1: no archived 200 capture before 20161222; 2016H2 is a full roster.
- 2020H1: no 200 capture between 20191121 and 20200807; 2020H2 is a full roster. The www-less and http URL variants were not searched. Both recorded in the charter's `listing_gaps`.
- Ranks of the name-only adjuncts need another source at stage 2.

## Owner questions
- None open. Reviewed files added: none.

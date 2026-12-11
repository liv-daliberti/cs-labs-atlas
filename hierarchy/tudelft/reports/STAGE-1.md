# Delft University of Technology (tudelft), stage 1: sources and captures

Date: 2026-12-11. Branch `agent/tudelft-s1` (not landed). Gate 0 pass. Gate 1 on the overlay coverage: no bad items, 2 departments, 4 reviewed gap years, `roster_years_open` 20, `roster_years_partial` 0 (see "What the 20 open years mean").

## Departments and slots
- ST (Software Technology) and INSY (Intelligent Systems), both EEMCS, both `coverage = "full"`. ESE, ME, QCE and DIAM are affiliated units with no slots; TPM-ICT and IDE stay deferred.
- Professors slots (both departments, EN and NL): `EEMCS professors EN|NL (ST|INSY)` at www.tudelft.nl/en/eemcs/the-faculty/professors and /ewi/over-de-faculteit/hoogleraren. One page holds both departments, so each slot has a chair-name `title_filter` (the research-group names under the `afdeling` heading).
- ST section slots: Algorithmics (alg.ewi staff-members 2016-2018; tudelft.nl people 2019-), Programming Languages (pl.ewi), Web Information Systems (wis.ewi), Distributed Systems, Embedded and Networked Systems / Embedded Systems / Networked Systems, Software Engineering (se.ewi, 2025-).
- INSY section slots: Multimedia Computing, Pattern Recognition and Bioinformatics, Cyber Security (2020-), Computer Graphics and Visualisation (tudelft.nl, 2022-), Computer Graphics (graphics.tudelft.nl/people, 2016-2021), Interactive Intelligence.
- Finding: ens.ewi.tudelft.nl is the Circuits and Systems group (Microelectronics, an affiliated unit), not ST's Embedded and Networked Systems. The slot and host were removed (its 5 plan rows remain as stale `unusable` rows).

## URL eras and formats (fixtures in tests/test_tudelft_*_formats.py, cut from stored captures, contact data removed)
- Professors page, three templates: 2018-12 to 2019H1 `table.contenttable`; 2019H2-2022 tables with `h2.afdeling`; 2023- `div.profile` cards. Formats `tudelft_professors_table|_afdeling_table|_grid`, dispatch `tudelft_professors_any`.
- Section pages: `tudelft_people_lines` (name line then professor/lecturer title), `tudelft_alg_staff_list` (alg.ewi 2016-2018), `tudelft_names_only` (cards or tables with no titles: Cyber Security, Interactive Intelligence, WIS 2016-2020), `tudelft_people_any` (lines, else names only), `tudelft_graphics_people` (graphics.tudelft.nl/people, the Professor and Faculty blocks, names only).
- Graphics site: lists people through the 2021-10-27 capture; from 2022-09 the archived captures are the tudelft.nl Computer Graphics page (a separate slot), so the slot ends 2021.
- Listing groups: ST 2016-2018, 2019-2022, 2023-2026; INSY 2016-2018 (graphics only), 2019, 2020-2021, 2022-2026.

## Captures and rows
- Chain: 32814989-94, 32816930-33, 32825085 (extra), 32825876 (final). `plan_fetch --check`: 0 unplanned. Plan: 118 ok, 39 unusable, 283 nocapture halves (a slot-half is nocapture when no 200 capture exists).
- `listing_rows.py tudelft` (overlay): 1,739 rows (plus 61 live rows), 263 people (INSY 174, ST 89). 28 entries were dropped without a quote.
- People per year (distinct names), INSY: 2016 4, 2017 7, 2018 13, 2019 61, 2020 69, 2021 98, 2022 117, 2023 128, 2024 74, 2025 38, 2026 32. ST: 2016 23, 2017 21, 2018 41, 2019 41, 2020 13, 2021 28, 2022 30, 2023 35, 2024 29, 2025 30, 2026 29. The INSY drop after 2023 and the ST dip in 2020 are source effects (names-only section pages end; 2020H1 has no capture), not departures.
- Live 2026H2 supplement: `hierarchy/tudelft/reviewed/live-listing-sources.json` (professors page fetched 2026-12-09, ST 13 and INSY 14 entries; four section pages recorded incomplete).

## What the 20 open years mean
The gate counts a year open when every listing group of that year has a missing slot. The section groups require all section slots, so a missing Distributed Systems or Pattern Recognition page opens the year even though the professors pages and other sections cover it. Professors pages hold full professors only. Names-only sections give names without ranks (PARTIAL: names, no ranks). Treat the 20 as "complete section coverage missing", not as empty years.

## Halves with no covering slot (listing_gaps in the charter, UNRESOLVED)
- ST: 2020H1.
- INSY: 2016H1, 2017H2, 2018H1.
- 2026H2 is covered by the live supplement. Each entry carries its ladder log.

## PARTIAL / thin evidence
- ST 2016-2018: only alg.ewi staff-members and wis.ewi; Programming Languages (pl.ewi) and Embedded and Networked Systems have no usable page (ens.ewi was the wrong group; es.ewi people has no 200 capture).
- Distributed Systems 2016-2026: empty or browser-built; its JSON endpoint (archived 2022-12-18) is an error page.
- Pattern Recognition and Bioinformatics: people page is an index of lab links. Algorithmics tudelft.nl pages list students only.
- Names only: Cyber Security 2020-2023, Interactive Intelligence 2019-2024, WIS 2016-2020.
- Ladder steps 3 (annual reports) and 5 (profile evidence) were not run in this pass.

## Robots (D-0141)
No archived robots.txt group names our crawler for any host. www.tudelft.nl: one file per year 2018-2026, Crawl-delay 10 in 2018-2020 files (binds manual probes), none from 2021; live robots allow. pl.ewi: 2016-10, 2017-03, 2018-03. graphics.tudelft.nl: 12 captures 2016-2026, Crawl-delay 2 in 2016-17 only; live host unreachable (Wayback only). alg.ewi, wis.ewi: no archived robots.txt (live 404 or unreachable). research.tudelft.nl (Pure): robots 403 plus Cloudflare challenge, not touched.

## Owner questions
1. Run ladder steps 3 and 5 (EEMCS annual report staff lists, profile evidence) for the 4 open halves and the PARTIAL sections? Recommend yes, as a second pass.
2. Accept professors-page-plus-names-only as the stage-1 roster standard for ST and INSY? Recommend yes, flagged PARTIAL, with ranks from stage 2.

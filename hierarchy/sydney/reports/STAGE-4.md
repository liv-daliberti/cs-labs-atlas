# Sydney stage 4

## Department-first pass (D-0187, D-0149, D-0191, 2026-12-18)

Gate 4 before: 33 open PIs (plus 4 "listing years []" PIs left to another worker). After: 4 open (those 4); 29 closed: 4 fully by sources, the rest by sources for some years and SEARCHED_NO_SOURCE for the others (25 PIs, 75 PI-years, 2 rounds each, `gap_ladder` logs every source kind per year).

Round 1, department level (kit, Wayback):
- 2018: the School of IT "Academic staff" list (list.php, memento 2018-05-03, 41 names, no ranks printed, kind department_page_same_year) names Bao, Gramoli, Mestre, Josiah Poon, Ying Zhou, Eades, Chang Xu (7 PI-years). It prints names only, like the 2017 list the census already counts.
- The CS academic-staff list is script-rendered from 2020 (stored mementos hold no names; the getMembersByCodeAndJobType service has no memento).
- Research-group and centre pages (algorithms, computer and systems architecture, human-centred technology/computing, CHAI, CAISE, visualisation, image processing, CDHPC), mementos 2020-2025, list "Our experts / Our people" with titles ("Professor Alan Fekete"): 46 PI-years closed (kind research_group_page_same_year). Some rows read "Dr" (Mestre, Josiah Poon, Chang Xu): research-group expert lists, counted as listings.
- ACFR (robotics.sydney.edu.au/our-people) mementos 2020, 2021, 2022, 2023, 2024, 2025 list "Stefan Williams Professor" and "Salah Sukkarieh Professor": 12 PI-years (research_centre_member_list_same_year).
Round 2, per PI: profile mementos are script shells (title in JSON services), few and sparse; stored profiles give the current title only; no own CV with a dated span in the stores. The ECE, AMME, EDU, SCI PIs (Zhu, Qiu, Atai, Suaning, Reimann, Mueller) have no school list memento in the gap years.

Marked searched_no_source: 25 PIs (see each entry's gap_ladder and note).

Owner decision (ruled D-0203): name-only lists (2018 School of IT list) and "Dr" group-page rows count as listings (same standard as the census's own listing years) (coordinator ruling for the owner, 2026-12-18).

## 2026-12-17 periods for census additions with no listing year (D-0189, D-0198, D-0199)

Reviewed periods (`s4_addperiods_20261218`) for the four additions admitted on non-ladder bases; each period covers the admitted post.

- Rohitash Chandra 2017-2019: his UNSW profile and own stored ORCID row date his Chancellor's Research Fellowship at the University of Sydney; end is the dated move to UNSW.
- Chentao Yue 2025 (ARC DECRA, own page); Adam Poulsen 2026 (ARC DECRA grant date on his official profile, lower bound).
- Andrew John Hill 2026 (D-0199 rung 3): official profile states the current post; the page's Wayback history holds one capture (2026-05-13), so our capture is the earliest dated source.

## Merged-years round (D-0187, 2026-12-18)

Commit 3d9f04e3e made the gate union the listing years of every row the build merges into one person, which reopened this PI. Worked by claude (merged-years worker) on the worktree s4-mergegaps; gate 4 before: 1 open, after: 0.

- **Xiuying Wang** (merged with the row Xiu Wang; listing years 2016-2022 and 2026; holes 2023, 2024, 2025). Two ladder rounds ran: round 1 department level (the CS staff list is script-rendered from 2020; research-group and centre pages of 2022-2025 do not name her), round 2 per PI (own staff-profile mementos 2023-2025 exist but are script shells with no name or rank; the profile JSON services have no memento; live REST answers 503).
- Marked searched_no_source (rounds 2, D-0191) for 2023, 2024, 2025; her papers of those years are not admitted. Gate 4: pass (25 searched_no_source). Owner may reverse the mark (remove `searched_no_source` from the entry) if a source is found later.

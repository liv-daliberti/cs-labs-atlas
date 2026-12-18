# UW-Madison stage 4: appointment periods

First pass (claude-s4-1210 chain, 2026-12-11; collected and committed by claude-s4-1217, D-0187).
`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods (2), both checked against their quotes: Suman Banerjee 2003 ("professor of Computer Sciences at
  UW–Madison since Dec 2003"), Alejandra Quintos 2022 ("joined UW–Madison in 2022 as an Assistant Professor").
- Gap years closed by dated department listings and profile captures (census-overrides `periods`, reviewed
  `periods_school_gaps`): 10 PIs.
- Gate 4 after the pass: 27 open, all UNRESOLVED gap years (mostly 2018) recorded as `unproven_years` with `why_unproven`.
  Next: the source ladder (D-0143).

## Source ladder (D-0143, 2026-12-17, claude-uwmadison-s4l-1217)

Starting point: gate 4 = 27 open PIs, all UNRESOLVED gap years (2017 and 2018 mostly; Rebecca Willett 2019).
Result: gate 4 = 0 open (pass). 27 PIs closed (reviewed periods `override_period_ladder_uwmadison_*`, ids with `s4_ladder_20261217`).
The department listing years were missing from Wayback (listings plan: INFO 2018 and ISYE 2017-2018 `nocapture`; the CDX for
directory.engr.wisc.edu/ie, isye.wisc.edu, ie.engr.wisc.edu and ischool.wisc.edu/faculty shows no 2017-2018 department list), so the
closing sources are UW-Madison's own dated catalog (the Guide), found by CDX under guide.wisc.edu:

- Guide "Faculty" list, 2017-18 edition, captured 2018-01-18 (guide.wisc.edu/faculty/; every UW faculty member with rank and unit,
  "SURNAME,FIRST / Professor / School Of Library & Information Studies"): 2018 for the 9 INFO PIs (Desai, Downey, Eschenfelder, Kim,
  Rubel, Senchyne, Arnott Smith, Whitmire, Rebekah Willett), ME (Zinn, Suresh) and ISYE (K. Liu, Radwin, X. Wang, DeCroix, Mendonca,
  Noyce, Sesto, Shah, M. Smith, Steege, Thomadsen). Same list captured 2017-10-04: 2017 for Mendonca and Maureen Smith.
- Guide graduate ISYE program page, 2017-18 edition (captured 2017-07-04, "Faculty: Professors ...; Affiliate Professors ..."): 2017
  for K. Liu, Radwin, X. Wang, Burnside, DeCroix, Greenberg, Noyce, Sesto, Shah, Steege, Thomadsen (surnames only; unique within the list).
- Guide graduate ISYE program page, 2018-19 edition (captured 2018-06-09): 2018 for Burnside and Greenberg; 2019 for Rebecca Willett
  ("Affiliate Faculty ... Rebecca Willett").
- Guide graduate Information program page, 2018-19 edition (captured 2018-06-09, "Assistant Professors Royston, Senchyne"): 2018 for Royston.
- ECE directory capture 2017-09-11 ("Barry D. Vanveen, Lynn H. Matthias Professor"; the census had not matched the spelling): 2017 for Van Veen.
Edition rule: an academic-year edition counts for the calendar year of its capture date.

## Searched-no-source sweep (claude-uwmadison-sns-1217, 2026-12-17, D-0191)

- Rebecca Willett 2019: MARKED searched_no_source (2 rounds: the ladder round's ISyE guide catalog, then the stored 2019 CS and ECE faculty lists, which omit her; the CS affiliate list has no 2019 capture). Her papers of 2019 are not admitted.

## Merged-years round (D-0187, 2026-12-18, claude-s4-1217)

Commit 3d9f04e3e made the gate union the listing years of merged rows, which reopened 2017-2018 for Laura Albert (merged with 'Laura Albert McLay', owner 2026-12-09) and Dharmaraj ("Raj") Veeramani. Both close from stored UW-Madison Graduate Guide ISyE faculty lists: memento 2017-07-04 ('Professors ... Veeramani ...; Associate Professors ... McLay ...', the only McLay on the faculty) and memento 2018-06-09 ('Raj Veeramani' under PROFESSORS, 'ASSOCIATE PROFESSORS Laura Albert'). Gate 4: 2 open before, 0 after.

# UVA stage 4

## Stage 4 first pass, runner output (claude-s4-1217, 2026-12-18, D-0187)
`periods_school.py` ran in worktrees/uva-s4b. Gate 4 on main goes from 9 open to 6, and all six left are 2018 gaps: Davidson, Khan, Mahmoody, Sullivan, Alemzadeh and Campbell. They go to the department-first round.
- Gaps: bridged periods (lower-bound start, no end) for Michael Albert, David Evans, Farzad Farnoud, Kevin Skadron and Lu Feng, from dated own or official pages that name them with a professor title.
  - Albert's own page says "John Tyler Associate Professor of Business Administration at the Darden School ... also held appointments in Computer Science". evcheck reported a MISS on this quote; it was checked by hand and is verbatim (a tag-split space).
- The coordinator reviewed the extracted periods (`faculty-periods.json`), and all four were kept: Yanjun Qi 2013, Skadron 1999, Weaver 1977 and Haiying Shen 2016. Each is the PI's own statement of the year they joined UVA at a professor grade.

## Residue round, department-first (UVA-S4RES3-1218, 2026-12-18)
Start: gate 4 open 6, all gap year 2018 (Davidson, Khan, Mahmoody, Sullivan, Alemzadeh, Campbell). End: open 0 (gate4_wt.py on this branch). No period written,
nothing bridged, no searched_no_source mark.

Step 1 (same page, other copies): CDX through the kit (2018 only) of www.cs.virginia.edu/people/faculty with and without :80, trailing slash, index.html, bare host, and
the prefix www.cs.virginia.edu/people (503 after backoff, 0 rows): no 2018 capture; engineering.virginia.edu/faculty: 0.
Step 2 (other department pages of 2018): prefix CDX of engineering.virginia.edu/department(s) gave 11 URLs, of which two are faculty-card pages;
www.ece.virginia.edu/faculty/ (24 URLs in 2018). Read and used:
- Engineering School Computer Science page, memento 2018-06-13 (sha 52f05dff): cards with titles for all six PIs (Davidson "Professor of Computer Science", Khan, Mahmoody
  "Assistant Professor", Sullivan "Associate Professor", Alemzadeh "Assistant Professor", Campbell "Assistant Professor , Computer Science and Electrical Engineering").
- ECE faculty list, memento 2018-01-25 (sha 06a951b0): Alemzadeh, "Bradford Campbell", Assistant Professor.
- Systems and Information Engineering page, memento 2018-04-01 (sha 80b78626): Alemzadeh, Assistant Professor.
- Khan's own page on the CS host (~smk9u), memento 2018-01-25 (sha 3bcce94c): "Assistant Professor Department of Computer Science University of Virginia".
Step 3 (UVA Record 2017-18 / 2018-19 faculty listings): not needed, step 2 closed every PI-year.

| PI | 2018 source kinds |
|---|---|
| Davidson, Mahmoody, Sullivan | department_page_same_year (CS page 2018-06-13) |
| Khan | department_page_same_year (CS page) + official_profile_same_year (own page 2018-01-25) |
| Alemzadeh | department_page_same_year x3 (ECE list, SIE page, CS page) |
| Campbell | department_page_same_year x2 (CS page, ECE list) |
Quotes omit the emails and phones printed beside the names.

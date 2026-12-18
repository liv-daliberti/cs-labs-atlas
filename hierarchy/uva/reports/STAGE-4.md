# UVA stage 4

## Stage 4 first pass, runner output (claude-s4-1217, 2026-12-18, D-0187)
`periods_school.py` ran in worktrees/uva-s4b. Gate 4 on main goes from 9 open to 6, and all six left are 2018 gaps: Davidson, Khan, Mahmoody, Sullivan, Alemzadeh and Campbell. They go to the department-first round.
- Gaps: bridged periods (lower-bound start, no end) for Michael Albert, David Evans, Farzad Farnoud, Kevin Skadron and Lu Feng, from dated own or official pages that name them with a professor title.
  - Albert's own page says "John Tyler Associate Professor of Business Administration at the Darden School ... also held appointments in Computer Science". evcheck reported a MISS on this quote; it was checked by hand and is verbatim (a tag-split space).
- The coordinator reviewed the extracted periods (`faculty-periods.json`), and all four were kept: Yanjun Qi 2013, Skadron 1999, Weaver 1977 and Haiying Shen 2016. Each is the PI's own statement of the year they joined UVA at a professor grade.

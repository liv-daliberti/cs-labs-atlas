# SNU stage 4: appointment periods

## First pass (claude-s4-1210 chain 2026-12-11; collected and reviewed by claude-s4-1217 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods: 14; 7 kept after reading every quote.
  - Removed 6 periods (Nam Soo Kim, Jong-Ho Lee, Sun Kim, Jungsuek Oh, Byoungyoung Lee, Javier Cha). Each quoted the Graduate
    School of Data Science page about Dr. Wen-Syan Li ("joined ... as a Full Professor in March 2020"), not the PI.
  - Removed U Kang 2018. The quote is a list of dated news items about awards, not an appointment statement.
  - Taekyoung Kwon: start 2008 -> 2004. His CV line "Feb. 2004 - Mar. 2008: Assistant Professor, Seoul National University"
    is the earliest SNU faculty year.
  - Kept: Chung-Kil Hur 2013, Bongki Moon 2013, Wen-Syan Li 2020, Hyunwoo Park 2021, Yong Lim 2015 (School of Law CV),
    Kyung-Boon Lee 2022 (associate professor, College of Medicine; 2019-22 clinical faculty is not professor rank).
- Gap years closed by dated listings and profile captures (census-overrides `periods`, reviewed `periods_school_gaps`): 7 PIs.
- Gate 4 after the pass: 30 open (29 UNRESOLVED gap years, mostly 2018). Next: the source ladder (D-0143).

# UW-Madison stage 4: appointment periods

First pass (claude-s4-1210 chain, 2026-12-11; collected and committed by claude-s4-1217, D-0187).
`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods (2), both checked against their quotes: Suman Banerjee 2003 ("professor of Computer Sciences at
  UW–Madison since Dec 2003"), Alejandra Quintos 2022 ("joined UW–Madison in 2022 as an Assistant Professor").
- Gap years closed by dated department listings and profile captures (census-overrides `periods`, reviewed
  `periods_school_gaps`): 10 PIs.
- Gate 4 after the pass: 27 open, all UNRESOLVED gap years (mostly 2018) recorded as `unproven_years` with `why_unproven`.
  Next: the source ladder (D-0143).

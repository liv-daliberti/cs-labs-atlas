# USC stage 4: appointment periods

## First pass (claude-s4-1210 chain 2026-12-11; collected and reviewed by claude-s4-1217 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods kept after reading every quote: Jernej Barbic 2009, Urbashi Mitra 2001, Christopher Torng 2023.
- Filip Ilievski: start 2019 -> 2022. 2019-2023 is his ISI Research Scientist span. The professor rank is "Research Assistant
  Professor, USC Computer Science (2022-2023)".
- Gap years closed by dated listings and profile captures (census-overrides `periods`, reviewed `periods_school_gaps`): 40 PIs.
- Gate 4 after the pass: 12 open (5 UNRESOLVED gap years; 7 PIs with no period, added to the census after this pass ran).

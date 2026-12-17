# USC stage 4: appointment periods

## First pass (claude-s4-1210 chain 2026-12-11; collected and reviewed by claude-s4-1217 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods kept after reading every quote: Jernej Barbic 2009, Urbashi Mitra 2001, Christopher Torng 2023.
- Filip Ilievski: start 2019 -> 2022. 2019-2023 is his ISI Research Scientist span. The professor rank is "Research Assistant
  Professor, USC Computer Science (2022-2023)".
- Gap years closed by dated listings and profile captures (census-overrides `periods`, reviewed `periods_school_gaps`): 40 PIs.
- Gate 4 after the pass: 12 open (5 UNRESOLVED gap years; 7 PIs with no period, added to the census after this pass ran).

## Source ladder (D-0143, 2026-12-17, claude-usc-s4l-1217, task USC-S4L-1217)

Gate 4 on the worktree: 12 open before, **0 open after (PASS)**. Every cited sha256 is in `schools/usc/raw/school-captures.sqlite`.

- **7 PIs with no period** (added to the census after the first pass): `periods_school.py fetch usc <names>` ran (their pages were
  already stored). Their only gap years were 2025 (ISE directory PIs: Ali Abbas, John Gunnar Carlsson, Maged M. Dessouky, Qiang Huang,
  Giacomo Nannicini, Johannes Royset) and 2021 (Morteza Dehghani). New reviewed periods start at each PI's first listing year, no end.
  - The six ISE PIs: viterbi.usc.edu/directory/faculty/ captured 2025-01-16 names each with a professor title.
  - Dehghani 2021: the CS directory captures of 2021 omit him; the Dornsife Psychology social-psychology faculty page, captured
    2021-02-26, reads "Morteza Dehghani (Ph.D., 2009, Northwestern University) Associate Professor of Psychology and Computer Science".
- **Hossein Hashemi, Massoud Pedram, Timothy M. Pinkston, Mahta Moghaddam (2021-2023):** the university-wide Viterbi directory
  (viterbi.usc.edu/directory/faculty/, captures of 2021-01-27, 2022-01-18, 2023-01-30) was already stored but not read as a listing for
  ECE: each names them with their ECE professor titles in all three years (the ECE directory minghsiehece.usc.edu has more copies).
- **Joseph J. Lim (2017-2019):** cs.usc.edu/people 2017-02-26 ("Lim, Joseph Assistant Professor"), cs.usc.edu/directory/faculty/
  2018-02-26 and viterbi.usc.edu/directory/faculty/ 2019-01-26 ("Joseph Lim Assistant Professor of Computer Science").
- Kinds: `department_roster_other_copy` (directory copies), `department_page_same_year` (Dornsife page).
- A rerun of `extract`/`gaps` over the whole school was started and stopped; its three tool-written files
  (department-gap-years, faculty-periods, gap-year-evidence) were reverted because the derived census is older than the reviewed
  one and the rerun would have dropped earlier closures. `schools/usc/derived/faculty-periods.json` and `holds.json` were rewritten
  by `extract` (derived data, regenerable).

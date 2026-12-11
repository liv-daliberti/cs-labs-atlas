# Columbia stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 36 open items
(PIs whose professor-rank span had listing gaps and no reviewed period).

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep columbia` (task COLUMBIA-S4-1210, coordinator claude-s4-1210).
- extract: 7 statements were found, and 4 were kept in `faculty-periods.json`: Peter N. Belhumeur (joined Columbia 2002),
  Angelos D. Keromytis (2001–2017, his own statement), Hod Lipson (joined 2015) and David D. Yao (Assistant Professor at Columbia
  from 1983). Yao was at Harvard in 1986–88, so 1983 is a lower bound that does not reach the 2016+ window.
  Changed by hand:
  - Julia B. Hirschberg 2012 removed: that year is the start of her term as department chair, not her appointment.
  - Itsik G. Pe'er 2008 removed: the quote is about his former student Yufeng Shen.
  - A duplicate Yao record was merged.
- gaps + deep: 6 PIs had every gap year closed by dated captures of their own pages (columbia.edu/~uni, ee.columbia.edu/~uni)
  and the Engineering Bulletin PDFs (2017–18, 2025–26). Each got a reviewed `periods` entry in `census-overrides-school.json`:
  Chris Wiggins, Adam N. Elmachtoub, John Wright, Michael I. Weinstein, Peter R. Kinget and Qiang Du.
  - 29 PIs got `unproven_years` and `why_unproven`.
  - No CDX lookup failed, so no redeep round ran.

**Gate 4: FAIL, 29 UNRESOLVED** (18 period, 106 contiguous listings). Gate 3 still passes. The open years fall in two blocks:
- 2018–2024 for 19 PIs, mostly EE, ME, BME, civil engineering and the Data Science Institute. They are listed in the 2017–18 and
  2025–26 Engineering Bulletins, and no dated department list or bulletin for the years in between is stored.
- 2024 alone for 6 IEOR PIs (Bienstock, Goldfarb, Sigman, Goyal, Faenza, Capponi), plus short IEOR/EE gaps for Iyengar, Sethuraman,
  Zhou, Anastassiou and Paisley.

Next: the source ladder (task COLUMBIA-S4L-1210). Work the Engineering Bulletin editions 2018–19 through 2024–25 first (one
dated edition per year would close most PIs), then archived department faculty pages.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (6 `periods`, 29 `unproven_years`).

**Not done here:** no census or build was re-run.

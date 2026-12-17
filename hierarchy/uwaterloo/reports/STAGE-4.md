# Waterloo stage 4: appointment periods

## First pass (claude-s4-1210 chain 2026-12-11/12; collected and reviewed by claude-s4-1217 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extract rewrote faculty-periods.json and dropped the reviewed Sibel Alumur Alev period (2014, from 2026-12-08). It is restored.
- New periods kept after reading every quote: Vijay Ganesh 2012-2023 ("a professor at the University of Waterloo from 2012
  to 2023"), Lukasz Golab 2011 ("I joined the University of Waterloo in 2011"), Kami Vaniea 2023 ("Associate Professor,
  University of Waterloo, September 2023 – Present").
- Removed 4 periods whose quote is an honour, not a start: Weihua Zhuang ("University Professor ... since 2021"), Michael
  Godfrey (industrial research chair 2001-2006), Bin Ma (University Research Chair 2008-2015), Tamer Özsu (Faculty Fellow
  2000-2003).
- Gap years closed by dated listings and profile captures (census-overrides `periods`, reviewed `periods_school_gaps`): 20 PIs.
- Quotes that ran into an email or phone number are cut before it (4 quotes).
- Gate 4 after the pass: 127 open (125 UNRESOLVED gap years, mostly 2018). Next: the source ladder (D-0143).

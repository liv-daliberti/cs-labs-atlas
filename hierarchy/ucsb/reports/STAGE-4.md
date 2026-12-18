
## 2026-12-17 periods for census additions with no listing year (D-0189, D-0195, D-0198)

Reviewed periods (`s4_addperiods_20261218`) for the additions admitted on undated or 2026 sources. Every start year comes from a stored copy; orcid.org was not contacted.

- Own ORCID employment row (D-0195, rung 1): Danielle Harlow 2007, Miriam Metzger 1997, Paul Atzberger 2006; Matthew B. Jones 1996 (research-responsibility post, D-0198).
- Own dated page (rung 1): John Martinis 2004 ("Professor at UC Santa Barbara since 2004"); Scott T Grafton 2006 (department bio "joined the UCSB faculty in 2006"; research-responsibility basis, listed under emeriti as Distinguished Recall Professor, no end claimed).
- Earliest dated official capture (rung 2, lower bound): Enoch Yeung 2020 and Jeff Moehlis 2020, Wayback 2020-04-08 College of Engineering directory.
- Carlos J. Garcia-Cervera 2018 (rung 2, lower bound): earliest dated official capture, Wayback 2018-07-09 of his Department of Mathematics page ("Ladder Faculty"); the page's kit CDX history starts that month.

## Stage 4 first pass, runner output (claude-s4-1217, 2026-12-18, D-0187)
`periods_school.py` fetch, extract, gaps, extend, truncated and deep ran in worktrees/ucsb-s4b. Gate 4 on main goes from 9 open to 1 (John E. Bowers 2018).
- Gaps: 17 PIs got bridged periods (start is a lower bound, no end claimed, `asof` the last evidence). Each comes from dated captures that name the PI with a professor title: the ECE faculty-page mementos of 2022-2024, Legrady and Visell from 2019, and others.
- The coordinator reviewed every extracted period (`faculty-periods.json`). Seven were kept: Hardekopf 2009, Niu 2024, Teel 1997, Hespanha 2002, Peng Li 2019, Xu Yang 2012, and Ceniceros 2000.
  - Ceniceros: the extract's end of 2018 was removed. It came from "2016-2018, Vice-Chair", an administrative role, and the same page says "2007-present, Professor".
  - Elizabeth Belding (2009) was dropped. Her quote dates a Vice Chair term, not her appointment.

## Residue round, department-first (UCSB-S4RES3-1218, 2026-12-18)
Start: gate 4 open 1 (John E. Bowers, gap year 2018). End: open 0 (gate4_wt.py on this branch). Nothing bridged; no searched_no_source mark.
- Step 1 (same page, other copies): CDX through the kit (2017-2019) of tmp.ucsb.edu/faculty (www and bare): mementos 2017-02 to 2017-07 and 2019-08 onward, none in 2018;
  www.ece.ucsb.edu/people/faculty, ece.ucsb.edu/people/faculty, www.ece.ucsb.edu/faculty and three Bowers profile URL variants: 0 captures; www.engineering.ucsb.edu/faculty: 0.
- Step 2 (other department pages): Materials Department faculty list (www.materials.ucsb.edu/people/faculty), 19 mementos 2017-2019, six in 2018. Two read: 2018-01-05 (sha afd6a58a)
  and 2018-07-09 (sha c007cb1f), both printing "John Bowers NAE Fred Kavli Distinguished Professor, Electrical & Computer Engineering Disinguished Professor, Materials" (the page's spelling).
  The 2018-01-05 memento is cited for 2018 (department_page_same_year).
- The census 2017 gap (TMP list years 2016 and 2019): also evidenced from the TMP list memento 2017-02-03 (sha c62ac1c3), cited for 2017.
- Step 3 (UCSB General Catalog 2017-18 / 2018-19): not needed.
Email omitted from quotes.

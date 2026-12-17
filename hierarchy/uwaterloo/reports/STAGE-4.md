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

## Source ladder (D-0143, 2026-12-17, claude-uwaterloo-s4l-1217)

Gate 4 on this worktree: 127 open before, 126 after (gap_unresolved 125 -> 124, period 24 -> 25). 134 PI-years are now proven per year
(40 PIs, `gap_year_evidence`, D-0149); only Hiren Patel closed completely (period). Every other PI keeps 2018 (and a few other years) open.

**Closed (dated department lists naming the PI with a professor title in the full-time faculty group):**
- ECE 2019 (Wayback 2019-08-21), 2021 (2021-01-17), 2022 (2022-06-25): `about/people/group/28`, "Our People - Full-time faculty";
  ECE 2020: the A-Z `about/people` list of 2020-08-14 (group column "Faculty->Full-time faculty"). These URLs were not in the stage-1 listing eras.
- SYDE 2019 (2019-11-22), 2020 (2020-08-11), 2021 (2021-03-03): `about/people/group/34`, "Our People - Full-time Faculty".
  Fieguth 2019 and 2021 are not closed: his title there is an Associate Dean title without "Professor".

**Still open, by department-year (ladder log per PI in `gap_ladder`):**
- CS, STAT, ECE, AMATH/C&O 2018: no archived department roster exists in 2018 (CDX exact and prefix queries; the CS 2018 `about/people/group/26-42`
  pages are student groups; ECE `our-people` 2018-10-29 is an index with no names; STAT `group/58` 2018-11-18 is doctoral students).
- SYDE 2017, 2018, 2022, 2023: no roster capture (SYDE rosters are archived only 2019-11, 2020-08, 2021-03).
- ECE: El-Saadany (listed only as adjunct in 2020, absent 2019/21/22), Tizhoosh (in SYDE lists 2019-21 only: ECE 2019-22 open), Mazumdar and the CS/ECE
  cross-appointed PIs 2018.
- Calendars: the 2016-17 undergraduate calendar "Faculty Members" page only points to department sites; 2018 graduate-calendar captures carry no faculty lists.
  No annual report with a faculty list was found in the capture stores.
- Not reachable through the kit: the Ontario Public Sector Salary Disclosure for 2018 (data.ontario.ca, University of Waterloo "Professor" rows) is a dated
  official list that names almost every PI with a professor title for calendar 2018 but gives no department; it is a large CSV, so it is reported for an owner ruling.

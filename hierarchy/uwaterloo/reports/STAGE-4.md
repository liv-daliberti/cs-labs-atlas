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

## Source ladder round 2 (D-0143, D-0188, 2026-12-17, claude-uwaterloo-s4l-1217)

Gate 4 on this worktree: 126 open after round 1, 30 after round 2 (period 25 -> 121, gap_unresolved 124 -> 30; the two no-period PIs Bin Ma and Tamer Oezsu now have periods).

- **Ontario Public Sector Salary Disclosure (D-0188, kind `official_salary_disclosure`).** Compendium CSVs fetched through the kit from data.ontario.ca
  (robots checked, crawl delay honoured), stored in schools/uwaterloo/raw/school-captures.sqlite table `live`:
  2017 sha256 5b8d08cfc6ed3857f76971bd46fb7295db7c8681fd7399e83726a98a4d22b4ff, 2018 5c28147877729f478b6aa6d294b65edda469c1834c4df9204c9b23f9ab62ce31,
  2019 474f1ca1c627261009c2956027dd4f038767a77b02deceb5ef06bf9ecccac01b, 2020 be9c2ca58d423a80ba8c3164064653f372904408e95dab9e4d42f057e47d173b.
  A year is proven when exactly one University of Waterloo row has the PI's full family name and given name, the title is Professor, Associate Professor or
  Assistant Professor (college titles and lecturers excluded) and the PI's department listings before and after the gap share a department. The quote is the CSV row itself.
  113 PI-years closed (2018 mostly; SYDE 2017; Fieguth/Tizhoosh/El-Saadany years in 2019-2020 where a row exists).
- **Own SYDE pages dated 2022:** Burns (2022-11-25) and Scott (2022-06-25), kind `profile_capture`.
- **Not proven (30 PIs):** nickname or short given names in the CSV (Tim/Timothy Brecht, Kate/Katherine Larson, Jeff/Jeffery Orchard, Ken/Kenneth Salem,
  Chris/Christopher Eliasmith, Anwar/Anwarul Hasan, Ian/James Ian Munro, Dan Brown, Charles Clarke), no row (Ghodsi, Day, Gorbunov, Ilyas, van Beek, Azad,
  Ponnambalam, El-Saadany), several rows, or a department change across the gap (Golab, Tizhoosh). Years 2021-2023: the ontario.ca disclosure is a search page behind a
  bot challenge and data.ontario.ca has no 2021-2023 dataset, so Fieguth 2021-23, Burns/McPhee/Tripp/Clausi/Coleman 2022-23 and similar stay open.
- Dated news items (D-0151) were not used: the salary disclosure closed Oezsu and Ma directly.

## Source ladder round 3 (D-0143, D-0188, D-0190, 2026-12-17, claude-uwaterloo-s4l-1217)

Gate 4 on this worktree: 30 open after round 2, 13 after round 3 (period 121 -> 138, gap_unresolved 30 -> 13).

- **D-0190 name variants (2018, Ontario file):** Brecht (Timothy), Larson (Katherine), Orchard (Jeffery), Salem (Kenneth), Eliasmith (Christopher), Hasan (Anwarul),
  Munro (James Ian), Feng (Mingbin (Ben)), each the only family-name row with that initial, same department before and after. Dan Brown, Charles Clarke, Shalev Ben-David untouched.
- **Waterloo-published salary disclosure pages** (uwaterloo.ca/about/accountability/salary-disclosure-2021, -2022, -2023; HTML tables, fetched through the kit, stored in `live`;
  sha256 baee121b..., 2c8c185a..., 6d485220... in the evidence items), same D-0188 rule: Fieguth 2021-22, Tripp 2022-23, McPhee 2022-23, Ponnambalam 2022-23, Zelek 2022, Cao 2022, Clausi 2023,
  Azad 2017/18/22/23 (surname "Lashgarian Azad"), plus compound surnames in the 2018 Ontario file (Ghodsi Boushehri, Ilyas Kaldas, Van Beek).
- **Still open (13):** El-Saadany 2018-22 (no Waterloo row any year; adjunct), Tizhoosh 2017-18 (SYDE then ECE, department changed) and 2022 (no row), Golab 2018 (ECE then CS),
  Burns and Fieguth 2023 (only administrative titles in the disclosure; no own page dated 2023), Scott 2017/18/2023, Ponnambalam 2017, Coleman 2022-23, Day, Gorbunov 2018 (no row),
  Dan Brown and Charles Clarke 2018 (ambiguous), Shalev Ben-David 2018 (the row is Shai).
- The SYDE `contacts/` CDX queries (Burns, Tripp, McPhee, Cao, Clausi) found no 2022-2023 captures. Daily Bulletin items were not searched.

## Searched-no-source sweep (claude-uwaterloo-sns-1217, 2026-12-17, D-0191)

Three ladder rounds (1-3 above) searched every open year; each PI's `gap_ladder` logs rosters (CDX exact and prefix), calendars, JSON feeds, own pages, the Ontario salary files of 2017-2020 (D-0188/D-0190) and the Waterloo salary disclosures of 2021-2023.
Marked searched_no_source (rounds 3), 13 PIs / 21 PI-years: Fieguth 2023; Ben-David 2018; Scott 2017, 2018, 2023; Burns 2023; Day 2018; El-Saadany 2018-2022; Golab 2018; Ponnambalam 2017; Tizhoosh 2017, 2018, 2022; Brown 2018; Clarke 2018; Coleman 2022, 2023; Gorbunov 2018. Their papers of those years are not admitted.
Not run: dated Daily Bulletin / news items (D-0151) were not searched in any round; they are the one untried kind for the 2022-2023 years (Burns, Fieguth, Scott, Coleman, Tizhoosh). Ambiguous salary-file name matches (Brown, Clarke, Ben-David "Shai") are an owner ruling candidate.

## Merged-years round (D-0187, 2026-12-18)

Commit 3d9f04e3e made the gate union the listing years of every row the build merges into one person, which reopened this PI. Worked by claude (merged-years worker) on the worktree s4-mergegaps; gate 4 before: 1 open, after: 0.

- **Oussama Damen** (merged with Mohamed Oussama Damen, ECE; listing years 2016, 2017, 2023-2026; holes 2018-2022). All five years closed by sources:
  - 2019: ECE "Full-time faculty" group page (about/people/group/28), memento 2019-08-21: "Mohamed Oussama Damen Professor".
  - 2020: ECE people page (about/people), memento 2020-08-14: "Oussama Damen Professor".
  - 2021: group/28, memento 2021-01-17: "Oussama Damen Professor".
  - 2022: group/28, memento 2022-06-25: "Oussama Damen Professor".
  - 2018: Ontario Public Sector Salary Disclosure 2018 (stored CSV, sha256 5c281478...): the only Waterloo row with family name Damen, given name "Mohamed O.", title Professor (D-0188, D-0197 (2)); ECE listings of 2017 and 2019 are the same department. No ECE people list memento exists for 2018 (CDX of people-profiles, about/people, group/*, profile/mdamen, ~modamen).
- Gate 4: pass (154 contiguous_listings, 138 period, 13 searched_no_source).

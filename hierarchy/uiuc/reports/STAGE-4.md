# University of Illinois Urbana-Champaign, stage 4: periods

Stage 4 for this school is recorded in `hierarchy/uiuc/reviewed/census-overrides-school.json` (reviewed periods, `year_proofs` from the Gray Book annual appointment rosters, `unproven_years` for gaps no dated source closes). This file holds the source-ladder log.

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 9 UNRESOLVED PIs, 62 PI-years. After: **5 PIs, 30 PI-years** (4 PIs closed; nothing marked accepted).

**What the sources are.** The Board of Trustees Gray Book (annual Urbana-Champaign appointment roster, one edition per August, 2016-2026, all stored in `live`) is the dated source for active years; it lists only people on active appointment. Every PI below has a run of Gray Book years and then no row, so the gaps are the years after the person left the roster. The department site cs.illinois.edu keeps one capture per profile URL (CDX prefix `cs.illinois.edu/about/people/all-faculty`, 2018-2026: 749 URLs, one capture each), 2020-08-05 for the emeritus profiles.

**Closed by D-0148 (retirement closes the period), period 2016-2019:**
- Roy H Campbell: Gray Book 2017 p59 and 2018 p55 list "Campbell, R H PROF" in 434 Computer Science (the same name form as the accepted 2016 row), and the department news item dated 2019-06-07 reads "After 43 Years, Roy Campbell Retires". Closes 2017-2019; 2020-2025 are post-retirement.
- Leonard B Pitt: Gray Book 2017 p61 and 2018 p58 (PROF row under an associate-head line), news dated 2019-03-14, "about to retire" this spring after 33 years. Closes 2017-2019.
- Marc Snir: news dated 2019-05-06, still "the Michael Faiman Professor of Computer Science", "officially end this summer when Snir retires". Closes 2019 (2016-2018 were already proven).
- Laxmikant V Kale: news dated 2019-08-20, "Kale retired from Illinois CS in June after 34 years, leaving as the Paul and Cynthia Saylor Professor of Computer Science". Closes 2019.
- Each retiree's cs.illinois.edu profile captured 2020-08-05 titles them Professor Emeritus (stored). The news pages are on siebelschool.illinois.edu (live, stored with sha256); the 2019 dates are the pages' own.

**Still UNRESOLVED (5):**
- Gul A Agha 2019-2025: Gray Book 2019-2026 has no row; 2020-08-05 profile "Emeritus Professor"; no page dates the retirement.
- David Padua 2021-2025: Gray Book 2020 PROF is the last row; 2020-08-05 profile "Donald Biggar Willett Professor in Engineering"; the live profile says Professor Emeritus with no date; the department faculty list captured 2021-01-23 (sha256 f7fcf9f59a356143fcfa9d7c7b9ba82ae20768ead34de8c93970f76de266b808) no longer names him while the 2020-06-26 all-faculty list (sha256 defa2c4ac317f0cdbeba6e762d56d3c4755ab1f2aa23d7a7b6806d6d07aca854) still does; a 2024 news item calls him "CS professor" but that proves no active year.
- Gerald F DeJong II 2017-2025: last Gray Book row is 2016; 2020-08-05 profile "Professor Emeritus", no date and no news item.
- Christopher Fletcher 2024-2025: last Gray Book row is 2023 (ASSOC PROF); the affiliate lists of 2024-04-06 and 2025-04-01 do not name him.
- Aditya G Parameswaran 2019-2025: no Gray Book row after 2018. The affiliate list captured 2025-04-01 names him "Adjunct Assistant Professor" (courtesy title); this is recorded in his `gap_ladder` and not as a period, because gate 4 treats any period as closing the whole PI (a one-year period dropped him from the list while 2019-2024 stay open). 2019-2024 have no source; his 2021-05-17 cs.illinois.edu profile capture holds no profile text.

**Not reachable / needs the owner:** the Board of Trustees meeting minutes (emeritus appointments with effective dates) would date the Agha, Padua and DeJong retirements; the kit has no listing of those PDFs and the host is not in the charter's `[[hosts]]`.

## Source ladder, leftovers round (D-0143/D-0148, 2026-12-11, task UIUC-S4L3-1211)
Gate 4 before: 5 UNRESOLVED PIs (Agha, Padua, DeJong, Fletcher, Parameswaran). After: 5 (no change). No gap was accepted.
- news.illinois.edu "faculty members, academic professionals retire" lists (host fetched live through the kit; robots allows `*`; not added to the charter because nothing was cited) exist only for 2011-2015 and name none of the five.
- Siebel School profiles, the Emeritus Faculty list and Agha's festschrift pages say "Emeritus" with no date.
- Fletcher and Parameswaran: Berkeley's own bio of Fletcher confirms the move without a year; Berkeley new-faculty news (2024-08, 2025-08, 2026-01) and the EECS new-faculty list do not name either.
- **Owner decision:** the Board of Trustees "Emeriti" agenda items (trustees.uillinois.edu, effective dates per person) are the dated source for Agha, Padua and DeJong, but `uillinois.edu` is in the charter's `excluded_hosts` and the agendas are .doc/.docx files the kit cannot read. Recommendation: allow trustees.uillinois.edu as a wayback/live source for retirement dates only (robots allows `*`) and add a .docx text reader to the kit.

## Searched, no source sweep (D-0191, 2026-12-17, task UIUC-SNS-1217)
Gate 4 before: 5 UNRESOLVED PIs (Agha, Padua, DeJong, Fletcher, Parameswaran; 30 PI-years). After: pass (0 open, 5 searched_no_source). No new fetch: every open year was searched in both earlier rounds (the D-0143 ladder and its leftovers round, both 2026-12-11) and logged in each PI's `gap_ladder` (CDX of cs.illinois.edu profiles and all-faculty lists, affiliate and emeritus lists, all Gray Book editions 2016-2026, news.illinois.edu retirement lists, Siebel School profiles, Berkeley new-faculty pages). Each PI carries `searched_no_source` with `rounds` 2 and decision D-0191; their papers of those years are not admitted. Still the owner's option: the Board of Trustees emeriti agendas (trustees.uillinois.edu, .doc/.docx) would date the Agha, Padua and DeJong retirements and reopen the years.

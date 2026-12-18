# Korea University: stage 4

## Stage 4 periods for no-listing-year PIs (D-0189, D-0195..D-0200) - 2026-12-17

Session claude-s4-1217 (task KOREA-S4-1217), branch agent/korea-s4b. Gate 4 had 77 open items, all "no period, listing years []"
(census additions admitted on undated or 2026 sources). Each now has a reviewed period in `census-overrides-school.json`
(`<name>.periods`, reviewed `s4_addperiods_20261217`), except one that stays open with `why_no_period`.

| rung / kind | PIs | start years |
|---|---|---|
| own stored ORCID employment row (D-0195), `explicit_appointment_statement` | 37 | 1993-2025 |
| own page or portal career span / appointment statement (D-0151), `profile_career_span`, `explicit_appointment_statement` | 20 | 1993-2025 |
| earliest dated official capture, Wayback (D-0189 rung 2), `earliest_dated_official_profile` | 13 | 2017-2025 |
| observed current statement (D-0199), `observed_current_statement` | 5 | 2026 |
| left open | 1 | |

Gate 4: 77 open before, 1 after (Jae-Bok Song, which carries `why_no_period`).

Notes on the choices:
- ORCID rows were read only from the copies stored in `schools/korea/raw/school-captures.sqlite` (orcid.org never contacted). Each period quotes
  the `affiliationName`, `roleTitle` and `startDate` (and `endDate`) slices of the same row, with the JSON pointer. Rows without a rank or without
  a start year were not used for rung 1. A row that names a future endDate (Young-Chai Ko, 2035) is a planned date and ends nothing.
- Ends: Pilsung Kang 2024, Hanseok Ko 2025, Jooyoung Park 2023, Byoung-Kyong Min 2025 (ORCID endDate), Dong Hoon Lee 2024 (own page span),
  Jaegul Choo 2019 (own bio, then KAIST), Insup Lee 2026 (teaching post Sep 2025 - Feb 2026, D-0198). Emeritus PIs (Jin Young Choi, Jong In Lim)
  have no dated retirement, so no end (D-0197).
- D-0196: Jungheum Park's period starts 2019 with the 연구교수 (research professor) years 2019-2021 that run into his 조교수 post; a lone 2014
  research-professor year is not contiguous and is not claimed. Seung-Won Jung starts with his 2020 assistant professorship (his 2011-12 Korea
  University research-professor and lecturer posts are separated by Samsung and Dongguk posts).
- Wayback was used through the kit's shared slot: CDX lists (from 2008) for the EE Korean and English faculty lists, the IE faculty and lab pages,
  the math people pages, icps.korea.ac.kr/people, comsys-lab.github.io/people, the faculty-portal page of Jong In Lim and the Robot Intelligence
  Lab page; earliest copies were fetched where they named the PI with a rank (EE Korean list 2024-10-09, EE English lists 2025-06-24 and
  2025-08-07, IE lab pages 2017-08-21 and 2019-09-23, ICPS people page 2019-03-30, ComSys people page 2023-02-03, faculty-portal page 2017-10-04).
  The English EE group page for computer engineering (gubun=5), the Korean list pages 2-5 and the IE faculty-list page copies carry no rank or
  were never archived.
- D-0199 (observed current statement, start = our 2026 capture year): Sung-Kwan Joo, Junhee Seok, Lynn Choi (EE official faculty lists),
  Kyungjae Lee (own bio on the co-advised Robot Intelligence Lab page), Duhwan Mun (own ORCID biography; no Korea University employment row).
- Flagged for review: Nakju Doh's start 2006 pairs two parallel lists (dates and posts) by row order; Hyunwoo J. Kim's ORCID shows a KAIST row from
  2025-02 but no endDate on the Korea University rows, so no end is claimed; Yong Sin Kim's page says "In 2014, he joined the faculty" without a rank.

Emeritus review (coordinator, D-0197(4)): the security portal lists Jong In Lim and Jin Young Choi as 명예교수 with no dated retirement.
Lim now ends 2019 (last dated independent source: the 2019 CyCon proceedings; the 2017-2024 faculty-portal copies repeat one unchanged profile).
Choi ends 2023 (his own People page footer 'Copyright © 2023'; no Wayback copy of the page). Both are lower-confidence ends, flagged. A stored-text
search of the other 73 PIs for 명예교수, 정년, Emeritus, retired and 前 found no other emeritus or retired tag (Dong Hoon Lee already ends 2024).
HeeSeok Kim: the 2026-08-10 Korea University Sejong Campus page naming him professor in the Department of AI Cyber Security is official, so his
period (start 2026, `earliest_dated_official_profile`) is closed.

Left open:
- Jae-Bok Song: listed by the School of Mechanical Engineering under Emeritus Faculty; his census page is an academy-membership list (the year is
  the membership year); no employment rows on his ORCID record.

## Last item: Jae-Bok Song (2026-12-18, D-0187, task KOREA-S4LAST-1218)

Gate 4: 1 open before, 0 after. Period 2017-2020 (reviewed `s4_last_20261218`), no `why_no_period`.

- Department-first, Wayback through the kit's shared slot (CDX of me.korea.ac.kr by prefix, then fetches). The School of Mechanical Engineering ran
  three URL eras: Jiniworks `/me/professor/fulltime.do` and `/emeritus.do` (captures 2017-03 to 2020-10), a gap with no archived faculty list
  (2021-2025), and the 2026 site `/faculty/fulltime.html`, `/faculty/emeritus.html` (first captures 2026-03-12). The English site (`/eng/faculty`) has no archived copies.
- Full-time list names him (송재복 교수, 지능로봇연구실) on 2017-03-28 (earliest copy), 2018-08-15 and 2020-10-24; the Emeritus lists of 2017-06-02 and
  2020-10-24 do not. The 2026-03-12 Emeritus (명예/퇴임교수) list names him. Start 2017 is a lower bound; end 2020 is the last dated full-time capture, so 2021-2025 is
  unobserved and the retirement year is undated (owner may prefer a later end or a stage-3 basis ruling).
- Not fetched: other copies of the same lists (2017-2018, 2020-02), his lab page and the KU faculty-portal profile (no CDX run for them; the department lists already settled start and end).

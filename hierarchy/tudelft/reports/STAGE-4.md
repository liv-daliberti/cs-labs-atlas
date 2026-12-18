# TU Delft: stage 4 (faculty periods and gap years)

Campaign: every school through gate 4 (owner 2026-12-17, D-0187), coordinator claude-s4-1217. Task TUDELFT-S4-1218.
No `faculty-periods.json` exists for this school; each PI is closed with `gap_year_evidence` in
`hierarchy/tudelft/reviewed/census-overrides-school.json`. All sources are Wayback captures (www.tudelft.nl is
wayback-only, charter host block); every sha256 cited is in `schools/tudelft/listings/raw/captures.sqlite` or
`schools/tudelft/raw/school-captures.sqlite`.

## Source ladder (D-0143, 2026-12-18)

Gate 4 before: 20 open ("no period": every listed PI had year holes and no stage-4 record). After: 5 open (see below).

### Department-years

- **INSY 2024** (nine PIs: Eisemann, Bidarra, Hildebrandt, Vilanova, Marroquim, Hoellt, Kellnhofer, Weinmann, Skrodzki).
  The 2024 half-year had no stage-1 capture of the Computer Graphics and Visualisation (CGV) people page. Step 1 found
  `graphics.tudelft.nl/people`, memento 2024-02-27 (CDX 200 in the cached list, never fetched as a listing): heading
  "Professor" (Eisemann) and heading "Faculty" (the other eight). One page, nine PIs. Honest limit: the "Faculty" heading
  prints no rank; it is the same list of the same group the census already counts for 2016-2021 (rank "other"), and the CGV
  pages of 2023-12-09 and 2025-01-08 print Associate/Assistant Professor for the same people.
- **ST Algorithmics 2019-2025** (De Weerdt, Bosman, Yorke-Smith): the census read only the 2016-2018 alg.ewi lists and
  the 2026 page, so 2019-2025 showed as holes although the Algorithmics people list is stored for 2019-10-20, 2021-09-28,
  2022-09-24 and 2023-05-31 (stage 1 marked them unusable: finding below). Those captures name all three with ranks.
  The EEMCS professors list (initials form: Prof.dr. M.M. de Weerdt, Prof.dr. P.A.N. Bosman) covers 2020, 2024, 2025.
- **ST EEMCS professors 2020-2022 and 2024** (Van Mieghem 2020-2022, Kuipers 2024): professors list mementos 2020-09-08,
  2021-03-04, 2022-05-15, 2024-03-13 name Prof.dr.ir. P.F.A. Van Mieghem (Network Architectures & Services) and
  Prof.dr.ir. F.A. Kuipers (Internet Science). The census holds these initials-form rows as separate persons
  ("Prof.dr. E. Eisemann" 2019-2026, "Prof.dr. P.A.N. Bosman", "Prof.dr.ir. F.A. Kuipers", "Prof.dr. M.M. de Weerdt"): the
  same chair and unit as the full-name rows of the neighbouring years (finding below).
- **ST Networked Systems 2024** (Iosifidis, Venkatesha Prasad, Zuniga): no people-list capture in 2024. Own staff pages
  (www.tudelft.nl/staff/<slug>) were found through the profile links of the stored 2023/2025 lists.

### Closed by PI

| PI | Years | Source |
|---|---|---|
| Mathijs de Weerdt | 2019, 2021-2023 | Algorithmics people list mementos 2019-10-20, 2021-09-28, 2022-09-24, 2023-05-31 |
| | 2020 | own page .../algorithmics/people/mathijs-de-weerdt/, memento 2020-08-07 ("I am an Associate Professor ... group chair") |
| | 2024, 2025 | EEMCS professors list 2024-03-13, 2025-11-19 (Prof.dr. M.M. de Weerdt) |
| Peter Bosman | 2019, 2021-2023 | Algorithmics people list (full professor, part-time CWI) |
| | 2020, 2024, 2025 | EEMCS professors list 2020-09-08, 2024-03-13, 2025-11-19 (Prof.dr. P.A.N. Bosman) |
| Neil Yorke-Smith | 2019, 2021-2023 | Algorithmics people list |
| | 2024, 2025 | own page .../people/neil-yorke-smith, mementos 2024-07-29 and 2025-07-10 ("Associate Professor") |
| Elmar Eisemann | 2024 | graphics.tudelft.nl/people 2024-02-27, heading "Professor" |
| Bidarra, Hildebrandt, Vilanova, Marroquim, Hoellt, Kellnhofer, Weinmann, Skrodzki | 2024 | same page, heading "Faculty" |
| P. Van Mieghem | 2020-2022 | EEMCS professors list 2020-09-08, 2021-03-04, 2022-05-15 |
| Fernando Kuipers | 2024 | EEMCS professors list 2024-03-13 |
| C. Witteveen | 2020 | own page .../algorithmics/people/cees-witteveen/, memento 2020-10-30 ("full professor in Algorithmics") |
| George Iosifidis | 2024 | own staff page www.tudelft.nl/staff/g.iosifidis/, memento 2024-03-03 (Software Technology / Networked Systems, "Assistant Professor") |

### Still UNRESOLVED (4 PIs, gate 4 open 5 including Edoardo Charbon, not touched: another session's branch)

- **Neil Yorke-Smith 2020**: no 2020 capture of the Algorithmics people list (NL: 2019-10-20 then 2021-03-01; EN from 2021-09);
  EEMCS professors lists 2020 do not name him; group home pages 2020 show news only; own NL profile first captured 2021-03-05;
  `/staff/n.yorke-smith` and `/staff/n.a.yorke-smith`: no capture; `/en/ewi/.../algorithmics/people*`: no capture.
- **Ranga Rao Venkatesha Prasad 2024**: Networked Systems people list has no 2024 capture; own staff slug has captures 2023 and 2025 only;
  the Embedded Systems former-members list (2024-03-03) gives only the transfer date 2022-12-31 (no end: D-0151).
- **Marco Zuniga Zamalloa 2024**: own staff page memento 2024-03-03 names the unit (Software Technology / Networked Systems)
  but prints no professor title, so it proves no rank; no other 2024 source.
- **"Sluit zoek" 2024**: not a person. It is the Dutch interface label "Close search" that the census read as a name on the CGV
  pages (2023-12-09, 2025-01-08, 2026-12-10), joined to the "Professor" heading (Eisemann's row). Needs a census fix, not a source.

### Findings for the coordinator

- The stored Algorithmics people captures of 2019-2023 are marked `unusable` in the stage-1 plan ("tudelft_people_lines parses 0
  person entries"): the format reader does not read the "Faculty / name / rank" layout of the tudelft.nl era, so these
  years became holes for the three Algorithmics PIs. A parser fix and census rerun would close them at the source.
- The census splits several professors into a full-name row and an initials row (Eisemann, Bosman, Kuipers, De Weerdt,
  Witteveen). The initials rows run contiguous; the duplicates should merge in a census rerun.
- Witteveen: the Algorithmics list prints "emeritus professor" (2018-09-30) and "Full Professor, Emeritus" (2019-2023), while his
  own page (2020-10-30, still online 2025) says "full professor". 2020 is closed on the own page (D-0148); if the owner reads
  emeritus as retirement in 2018, his period ends 2018 and all later years drop (owner question).

### Coordinator review (2026-12-18, claude-s4-1217)

- All 35 gap_year_evidence items re-checked: each sha256 is in a tudelft store, every quote piece is in the capture text, and each capture year equals proves_years.
- CGV 2024 (graphics.tudelft.nl/people, memento 2024-02-27): the page's "Faculty"/"Professor" headings are the same group roster the census already counts as a listing for 2016-2021, so the 2024 rows close like-for-like (as D-0205(2)); the adjacent 2023-12 and 2025-01 copies give the ranks.
- Witteveen: the round-1 2020 closure (undated own-page bio) is replaced by a period 2016-2018. The Algorithmics group staff list (alg.ewi.tudelft.nl/people/staff-members) prints "Cees Witteveen, full professor, chair" from 2016-04-15 to 2018-03-28 and "Cees Witteveen, emeritus professor" on 2018-09-30; retirement on the institution's own page ends the period (D-0148(1)), and later "Full Professor, Emeritus" rows are not a faculty rank (D-0196).
- Open after this round: Yorke-Smith 2020, Venkatesha Prasad 2024, Zuñiga Zamalloa 2024 (round 2 before any D-0191 mark); "Sluit zoek" (a Dutch interface label, "close search", parsed as a name: a stage-2 census row to drop, not a stage-4 item); Edoardo Charbon (periods on the unlanded branch agent/tudelft-papers-1216).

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

## Stage 4 after the stage-2 redo (D-0187 owner takeover, 2026-12-19, claude-s4-1217, task T1126)

The stage-2 redo (claude-tudelft-papers-1216, 6decebbd4) rebuilt the census to 310 persons and added the accepted people of other units through census-additions. Gate 4 then showed 170 open: listings sampled in 2019, 2022 and 2025 left 2020, 2021, 2023 and 2024 as gaps, and interpolation is not allowed (D-0146). The work ran department-first in three parts (A: EEMCS/Microelectronics, B1: TPM, B2: 3mE/CEG/IDE/other), plus a 3-PI round, using the Delft session's archived-URL index (sweep11.json) and the merged capture stores.

- Coordinator steps: renamed the round-1 keys to the new census names ('Prof.dr. C. Witteveen' to 'Cees Witteveen', 'Prof.dr.ir. P. Van Mieghem' to 'P. Van Mieghem'); dropped the orphan 'Sluit zoek' entry; kept the Delft session's Charbon, de Ridder, Zlatanova and Teixeira periods unchanged.
- Rulings used: D-0203(2), D-0214 (dated own staff or group page without a printed rank, with rank proven in the same unit before and after), D-0148 (Bouwman, Hansen and Lukosch periods end where dated sources show the move), and D-0191 (19 marks after two logged rounds).
- Result: 419 new evidence items over 162 PIs, all re-verified against the tudelft stores; 13 periods; 19 searched_no_source marks; gate 4 passes (contiguous 405).

### STAGE-4.section-3pi

## Source ladder, round 2 (D-0143, D-0191, 2026-12-18, prep copy; base main 6decebbd4)

Three PI-years left open by round 1. Wayback only, through the kit's shared slot (queue wait about 10 min per request).

- **Ranga Rao Venkatesha Prasad 2019-2022 (closed by source).** Embedded and Networked Systems people lists print the short name
  "Venkatesha Prasad" with a professor title: mementos 2019-09-19 (assistant professor), 2020-09-19, 2021-04-14, 2022-05-17 (associate
  professor). Identity basis: the reviewed alias "Venkatesha Prasad" = "Ranga Rao Venkatesha Prasad" in census-name-aliases.json (ENS page
  2022-05-17 and NS page 2023-02-09). One gap_year_evidence item per year, kind department_page_same_year.
- **Venkatesha Prasad 2024, Zuniga Zamalloa 2024, Yorke-Smith 2020 (D-0191 marks, rounds 2).** Round 2 searches (all different from round 1):
  NS lab page 2024-04-16 (Zuniga "Head of the STEAM Lab", no rank), NS education page 2024-02-29 (no staff), EN staff slug CDX (no 2024),
  EEMCS 2024 news prefix (40 items, none names them), Extreme IoT lab page (no 2024 capture); Algorithmics course pages 2020-08-08 and
  2020-10-20, MSc projects page 2020-09-23, 2020 EEMCS news prefix (48 items). None prints a professor title for the year.
- Candidate the coordinator may prefer to a mark for Yorke-Smith 2020: MSc projects page memento 2020-09-23 (sha256 8bf979a1...), which lists him
  among "our staff members" and as supervisor of about 15 projects, with no title (weaker than D-0151; like-for-like with D-0205(2) only if the owner accepts group-staff pages).
- Gate on the copy: gap_unresolved 3 -> 0; searched_no_source 3.

### partA.section

## TU Delft part A (Microelectronics, QCE, ESE, EEMCS) gap years, prep round 1 (2026-12-19)

Scope: 49 PIs. Closures are `gap_year_evidence` items (D-0149) in `census-overrides-school.json`; every sha256 is in `schools/tudelft/raw/school-captures.sqlite` or `listings/raw/captures.sqlite`. 145 items: 139 `unit_listing_other_year`, 6 `profile_capture`. By year: 2018: 2, 2020: 30, 2021: 31, 2022: 2, 2023: 41, 2024: 37, 2025: 2.

### Sources (department-first)
| Year | Page | Memento | PIs |
|---|---|---|---|
| 2018 | microelectronics People (:80 URL) | 2018-01-14 | 2 |
| 2020 | microelectronics People | 2020-09-30 | 17 |
| 2021 | microelectronics People | 2021-07-27 | 17 |
| 2023 | microelectronics People | 2023-04-02 | 22 |
| 2024 | microelectronics People | 2024-05-29 | 20 |
| 2020/21/23/24/25 | EEMCS professors list (full professors) | 2020-09-08, 2021-03-04, 2023-03-13, 2023-12-10, 2024-03-13, 2025-11-19 | 8 per year, + Terhal 2025, Cotofana 2023/24 |
| 2020/21/23 (+2022) | ESE IEPG staff (NL 2020-08-06, EN 2021-10-23, 2022-07-02, 2023-03-23) | | Tindemans, Cvetkovic, Stefanov, Lekic |
| 2020/21 | ESE DCE staff | 2020-08-03, 2021-04-12 | Dong, Soeiro |
| 2024 | Q&CE staff | 2024-03-03 | Feld, Wong, Al-Ars, Bishnoi, Litjens, Strydis |
| 2021-25 | Distributed Systems / Data-Intensive Systems people | 2021-09-27 .. 2025-07-11 (stored, never read for her) | Lydia Chen |
| own pages | Chen 2020-09-21; Wong 2023-06-06; Al-Ars 2023-02-03; Bishnoi 2023-02-09; Strydis 2023-01-26 | | profile_capture |
| D-0214 | Lekic own page 2024-05-23 (ESE > IEPG, no rank); Feld group page 2023-02-05 (Academic Staff) | | 2 |
Ranks counted: professor-rank titles only (full, associate, assistant, part-time, guest). Titles come before the name on ESE pages, after it on microelectronics and Q&CE pages; quotes follow page order.
New fetches (kit, shared slot): 4 microelectronics lists + 2018, 4 ESE lists, Q&CE staff 2024, 5 per-person pages, 3 group/home pages, about 20 CDX answers (cached).

### Left open (3 PI-years, round 1; no D-0191 marks)
- Simon Tindemans 2024: no 2024 capture of the IEPG staff page, nor of his staff slug (CDX /staff/ and /en/staff/); IEPG home 2024-02-23 names only Stefanov. Next: own homepage / Pure / dated 2024 news.
- Milos Cvetkovic 2024: same; /staff/m.cvetkovic-3 has a 2024-06-05 capture, not fetched (identity unchecked; possibly another Cvetkovic). Next: fetch and verify, then D-0214.
- Remco Litjens 2023: no Q&CE staff capture in 2023; his NAS page 2023-03-20 names no unit. Next: dated 2023 news or thesis pages.

### Owner/coordinator questions
1. Name-variant rows (Alex Stefanov for Alexandru Stefanov; Lydia Chen for Lydia Y. Chen) were accepted on the same unit/title; recommend accept.
2. 2023 Q&CE CE-section list (2023-02-02) prints names with no ranks; not used (rank not shown). Own-page bios used instead.
3. Cotofana 2023 closed by the EEMCS professors list of 2023-12-10 (Prof.dr.); recommend accept.

### Rule slips
None known. One fetch (staff/w.j.wong 2023-12-06) was a different Wong (not used); some redundant fetches were stopped by PID.

### Round 2 (2026-12-19): Tindemans 2024, Cvetkovic 2024, Litjens 2023
Searches (all kit, Wayback): fetched staff/m.cvetkovic-3 (2024-06-05): it is Marko Cvetkovic (Mechanical Engineering > Cognitive Robotics), not the IEPG PI, so not evidence. CDX 2024: /staff/m.cvetkovic and /staff/s.h.tindemans 0; IEPG NL-era prefix 15 pages (contact, news, projects, publications), no staff list; ESE department staff and people URLs 0. CDX 2023: Q&CE staff NL-era URL 0, NAS section 0, /staff/ and /en/staff/ r.litjens 0.
Result: D-0191 marks (rounds 2) on Tindemans 2024, Cvetkovic 2024, Litjens 2023; each has the neighbouring years proven in the same unit with rank. Gate on the copy: pass, open 0 (searched_no_source 19 school-wide). Owner question: accept the three D-0191 marks (recommend accept; a round 3 would need own homepages or news not in the archive).

### partB1.section

## TU Delft TPM (ESS, MAS, VTI) gap years, prep part B1 (2026-12-19, round 1)

Scope: 42 PIs of the Technology, Policy and Management departments (ESS, MAS, VTI; Herder also PE). Gap years 2020, 2021, 2023, 2024.
All sources are Wayback `id_` captures stored by the kit in `schools/tudelft/raw/school-captures.sqlite` (every sha256 cited was re-checked there).
Closures are `gap_year_evidence` items in `census-overrides-school.json` (per D-0149; kind `unit_listing_other_year` for staff lists, `profile_capture` for a per-person page). Quote form: the rank heading as printed, `[...]`, the name line as printed (these list pages print the heading before the names).

### Sources used (department-first)
| Year | Page (same URL as the stored 2019/2022/2025 listing) | Memento | PIs closed |
|---|---|---|---|
| 2020 | ESS people (old URL era) | 2020-08-10 | 11 |
| 2020 | MAS people | 2020-08-06 | 8 |
| 2020 | VTI people | 2020-07-15 | 9 |
| 2021 | ESS / MAS / VTI people | 2021-01-23 / 2021-01-17 / 2021-01-23 | 10 / 8 / 9 |
| 2023 | ESS full / associate / assistant professors (new URL era) | 2023-04-02 / 2023-03-21 / 2023-01-25 | 5 / 5 / 2 |
| 2023 | MAS people (complete page, all ranks) | 2023-12-04 | 13 |
| 2023 | VTI full / associate / assistant professors | 2023-01-29 / 2023-02-06 / 2023-02-06 | 5 / 4 / 3 |
| 2024 | MAS professors | 2024-03-28 | 4 (Verbraeck, Warnier, van Eeten, Kwakkel) |
| 2023-24 | own pages: Ding (staff page 2023-01-09), van der Voort 2024-02-27, Parkin 2024-02-27, van Wegberg 2024-03-02, Gurses (TPM profile 2024-10-20) | | 1 + 4 |
Ranks counted: full, associate, assistant professor headings only. A name under "Professors Emeriti and Previous Staff Members", Researchers, Postdocs or Management team alone was not counted (see below).
New fetches: 16 department-list captures, 8 per-person captures, 9 CDX answers (cached in the store). Wayback was the only host used (slow shared slot, 15 s spacing, a CDX 503 for staff/b.wagner retried with back-off).

### Closures by year (PI-years)
2020: 28, 2021: 27, 2023: 38, 2024: 8 (total 101 evidence items; 34 of the 42 PIs fully closed).
Fully closed: Ding, Verbraeck, Santoni de Sio, Brazier, Rezaei, Duran, Janssen, Warnier, van Eeten, Ming Yang, Vermaas, van Gelder, Dobbe, Gurses, Comes, Dignum, Tan, Lukszo, Chappin, de Reuver, Bharosa, Kwakkel, Ubacht, Parkin, van de Poel, van de Kaa, van den Hoven, Ortt, van der Voort, Stankova, Kudina, van Wegberg, van Beers, Roeser.

### Still open (gap_ladder logged in the overrides; no D-0191 marks)
| PI | Year(s) | What was searched | Next source (round 2) |
|---|---|---|---|
| Carlos Ganan | 2024 | MAS list has no 2024 capture; assoc/assist sub-lists none in 2024; own staff page 2024-03-02 prints no title | 2024 TPM news / Pure profile / NL twin of the MAS list |
| Heide Lukosch | 2024 | same MAS gap; staff slug h.k.lukosch has no 2024 capture | same; Pure profile 2024 |
| Savvas Zannettou | 2024 | same; own staff page 2024-03-02 prints no title | same |
| Ben Wagner | 2024 | same; staff-slug CDX for 2024 got 503s | slug CDX again; his move to another employer may end the period (D-0148) |
| Amineh Ghorbani | 2024 | ESS 2024 lists do not name her (she is in MAS); staff-slug CDX not answered | slug CDX; MAS 2024 sources as above |
| Harry Bouwman | 2021 | ESS list 2021-01-23 prints him under "Professors Emeriti and Previous Staff Members" (2020: associate professors, closed) | dated emeritus/retirement statement (D-0148) |
| Helle Hansen | 2020, 2021 | ESS lists 2020/2021 print her under "Previous Staff Members"; no staff-page capture | departure date (Groningen), D-0148 |
| Paulien Herder | 2020, 2021 | same previous-staff heading in ESS; 3mE Process & Energy people pages 2020-08-03 and 2021-03-01 are stored but carry no names | news/Pure profile 2020-21; her 3mE page when names render |

### Owner questions
1. Bouwman, Hansen and Herder sit under "Professors Emeriti and Previous Staff Members" in the ESS lists from 2020 or 2021 and the census counts those rows as 2022 listings. Recommend: treat that heading as not an active listing, find the retirement/departure statement (D-0148) and end their periods, instead of closing years.
2. Do 2024 staff pages that name the unit but print no title (Ganan, Zannettou) count? Recommend no (rank not proven).

## Round 2 (2026-12-19): the six open PIs

Rulings applied: D-0214 (own staff page), D-0148 (departure/emeritus ends the period), D-0191 (two logged rounds). Sources are Wayback `id_` captures stored by the kit; every sha256 is in `schools/tudelft/raw/school-captures.sqlite`. The staff-slug CDX queries answered 503/no answer again (backed off; one at a time); the archive's nearest-memento request on the exact URL was used instead.

| PI | Before | Result | Source |
|---|---|---|---|
| Ghorbani | gap 2024 | closed 2024 (D-0214) | own staff page memento 2024-02-22: unit Multi Actor Systems, "Associate professor" printed in the profile text |
| Bouwman | gap 2021 | period 2019-2020 (D-0148) | ESS lists 2019-07-18 and 2020-08-10 (associate professor); own profile 2020-11-27 in the previous-staff branch; list 2021-01-23 previous staff; 2025 list "Emeritus Prof.dr." |
| Hansen | gaps 2020, 2021 | period 2019-2019 (D-0148) | ESS list 2019-07-18 (assistant professor); own profile 2020-11-27: "former Assistant Professor"; lists 2020-08-10 and 2021-01-23 previous staff |
| Lukosch | gap 2024 | period 2019-2019 (D-0148); round-1 closures for 2020, 2021, 2023 withdrawn | MAS list 2019-07-22; her own page, memento 2020-08-13 (Former Employees): move to the University of Canterbury from 2019-11-01 |
| Wagner | gap 2024 | D-0191 mark (2 rounds) | no 2024 memento of his staff page (nearest 2023-02-02); profile probes 404/403 |
| Herder | gaps 2020, 2021 | D-0191 mark (2 rounds) | see below |

Findings that change round 1: (1) Lukosch's own page proves she left on 2019-11-01; the MAS lists of 2020-08-06 and 2021-01-17 were not updated, and from 2022 the lists print her under Guests with "Associate Professors" only as her role label. (2) The 3mE Process & Energy people pages of 2020-08-03 and 2021-03-01 do print names (Boersma, Henkes and others); Herder is absent from them, though listed in 2019-08-17. Round 1 had read them as name-less. (3) Herder's staff slug has no memento before 2022-09, where it redirects to a faculty-dean profile page (different page, not followed). She is also under the previous-staff heading in every ESS list 2019-2022.

Owner questions
1. Lukosch: accept that the Guests rows (2022, 2023, 2025) are not an active professorship and that the period ends 2019? Recommend yes (her own dated statement). Same for the previous-staff rows of Bouwman, Hansen and Herder.
2. Bouwman: no printed retirement day was found; the period ends 2020 on the heading change between 2020-08-10 and 2020-11-27. Recommend accept.
3. Herder: she is dean of a TU Delft faculty from at least 2022; a dated 2020-21 source for her professor post (Pure, news, or a faculty page) would turn the mark into a period. Recommend keep the mark.

### partB2.section

# TU Delft part B2 (74 PIs), round 1 closures

Private copy: partB2/hierarchy/tudelft/reviewed/census-overrides-school.json (base round-trips byte-identically; 74 new entries, no main entry changed; diff of main vs copy has no removed lines, no emails or phone numbers, contact_scan 0). All 154 cited sha256 values are in the tudelft stores. Gate 4 on my 74 PIs: 74 open before, 29 open after (gate-after in b2work/gate-after.txt).

## Sources used (all kit Wayback id_ captures)
- EEMCS "Professors" list (initials form): Aardal 2020/21/23/25, Vuik 2020/21, Gijswijt 2023.
- 3mE COR people list: 2019, 2020, 2021 (15 PIs), 2023 (Vardar). 3mE DSC professors list 2020, 2021 (11 PIs).
- 3mE MTT people 2020/21; CEG TP staff 2020/21; GRS staff 2020/21/23; WM staff 2020/21; AE ANCE people 2020/21; ATO people 2020/2023; AESE 2023/24; IDE research/people 2023, SDE 2023, Professors and Assistant-professors pages 2024.
- Per-person pages: Pouwelse, Chen, Varbanescu, Roos, Spaan (own DS/Algorithmics pages 2020); Hanssen 2024 (/en/staff); Steele-Dunne 2024 (GRS page); Song 2024 (IDE page).
- DIAM NA people (Moller) 2022-2024.

## Closures by year
2019 Hellendoorn; 2020 and 2021 most COR/DSC/MTT/TP/GRS/WM/ANCE PIs and Aardal/Vuik, 2020 five EWI own pages and Sharpanskykh; 2022-2024 Moller; 2023 Vardar, Gijswijt, Aardal, Teunissen, Hanssen, Steele-Dunne, IDE five+three, AESE; 2024 Hanssen, Steele-Dunne, Song, IDE professors (3) and assistant professors (3), AESE; 2025 Aardal. 154 PI-year items in all.

## Left open (next source per PI)
- 2017-2018 De Schutter, Verhaegen, van Wingerden, Keviczky, van den Boom, Babuska, Hellendoorn, Alonso-Mora: no archived 2018 DSC/COR people list (3mE organisation and filter CDX 2017-18). Next: DSC People 2017-04-21 (fetched slot pending, not stored), dcsc.tudelft.nl 2018 pages, MSc lecturer lists.
- 2018 Cesar, Wang, Liem, Urbano (MMC): mmc people page has no 2018 capture. Next: own homepages 2018, EWI news.
- 2020 Gaydadjiev, Iosup, Goncalves, Alderliesten, Abeel: no stored 2020 list or title; person-page/CDX queries pending. Sips 2020: own page says emeritus (not a PI rank), left open. Rellermeyer 2020: only "joined 2017 as Assistant Professor" (D-0151), left open.
- 2024-2025 Demirovic, Lukina, Dumancic, Alderliesten: 2024 /en/staff page prints no professor title; 2025 captures not fetched. Next: 2025 person pages or the EEMCS lists.
- Horvath 2024 (not on IDE Professors 2024; Professor on SDE 2025). Hanssen, Steele-Dunne, Moller 2025. Kok 2023-25 (DSC people 2023 is a hub page). Vardar 2024-25 (path moved; /staff/y.vardar/ 2024-03-03 indexed, not fetched). Sharpanskykh 2021-22 (no ATO list capture found).
- Wayback slot backlog was 10-14 min per fetch, so the last queued fetches/CDX did not arrive in time; they were stopped (my PIDs only). No searched_no_source marks used; ladders for every open year are in gap_ladder.

## Owner questions
1. Moller 2022-24: "Dr." under a staff heading on the NA people page counted as a listing row (D-0196/D-0203); accept?
2. Sips: end his period at retirement (emeritus list 2018-12-15) per D-0148, rather than closing 2020?
3. Horvath 2024: treat as a D-0148 departure/retirement if a source shows it?
4. Initials-form EEMCS professors lists used for full-name PIs (Aardal, Vuik, Gijswijt): accept with note?

# Round 2 (B2)

Copy: partB2/hierarchy/tudelft/reviewed/census-overrides-school.json (parent copied in first; r1.json is the round-1 state; 0 other-part entries changed; diff r1 vs now: only B2 entries, 30 new evidence items, no emails/phones, contact_scan 0). Gate 4 on the 74 B2 PIs: 29 open before, 0 open after (13 of them closed by D-0191 marks, see below).

## Closures by source (30 PI-years, 17 PIs)
- DSC "People" staff page 2017-04-21 (www.dcsc.tudelft.nl/People/): De Schutter, Verhaegen, Babuska, Hellendoorn (department head, prof.dr.ir.), Keviczky, van den Boom, van Wingerden, Alonso-Mora, all 2017.
- DSC "People" staff page 2018-04-22 (round 1's CDX had missed it; the prefix query returns 52 captures for 2018): De Schutter, Verhaegen, van Wingerden (listed under Professors), Hellendoorn, Keviczky, van den Boom, all 2018.
- Own homepages: Babuska 2018 (dcsc ~rbabuska 2018-09-28, "Prof. Dr.", Cognitive Robotics), Alonso-Mora 2018 (2018-08-06, Assistant Professor, moved to Cognitive Robotics), Urbano 2018 (julian-urbano.info short bio 2018-08-16, Assistant Professor in MMC since April 2017, D-0151), Moller 2025 (DIAM page 2025-02-15, Associate Professor, ruling 1 not needed for this year).
- DCSC "People > Professors" (new /en/me/ path): Kok 2024 (2024-02-24) and 2025 (nearest capture 2025-12-28 served for the 2025-09-26 request; year 2025), under "Associate professors".
- Dumancic 2025 (Algorithmics person page 2025-04-16, states Assistant Professor).
- D-0214 (own staff or group page names the unit, rank proven in the same unit before and after): Abeel 2020, Rellermeyer 2020, Demirovic 2024 and 2025, Lukina 2025, Vardar 2024 and 2025, Kok 2023. Notes in each item. Weakest: Demirovic 2025 (stored text has no name heading, only the unit lines and author lists).
- Sips 2020: own page prints "Full Professor (previous Chair, emeritus)"; counted because the census already counts the same wording on the DS lists of 2019 and 2021. No source dates his emeritus start, so no D-0148 period (ruling 4).

## D-0191 marks (rounds 2, one dict per PI, each year logged in gap_ladder)
Cesar, Wang, Liem 2018 (MMC); Gaydadjiev 2020; Iosup 2020; Goncalves 2020; Alderliesten 2020, 2024, 2025; Lukina 2024; Dumancic 2024; Horvath 2024; Hanssen 2025; Steele-Dunne 2025; Sharpanskykh 2021, 2022. Round-2 searches (all different from round 1): CDX of the MMC/DS/QCE/Algorithmics/Bioinformatics-lab/GRS/ATO/IDE trees for the year, CDX per-person slugs (/staff, /en/staff), own-site CDX (cynthialiem, pablocesar, nas people), plus fetched group pages with no names (MMC 2018-08-29, COR 2018-11-16, CE 2020-10-21, PRB 2020-12-03). Wayback was slow (503s); a few queries ended without answers, listed in b2work/r2d*.log.

## Owner questions
1. Sips 2020: accept "Full Professor (previous Chair, emeritus)" as a rank, since the census counts the same wording in 2019 and 2021? Alternative: drop the item and end his period at retirement if a source for the date turns up.
2. Marks cover 14 PI-years where round 2 found no source; for Horvath 2024 the IDE "Former professors" page of 2022-12-08 suggests a possible retirement, but nothing dates 2024.
3. Demirovic 2025 item is thin (no name heading in the stored text): accept?

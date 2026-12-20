# ETH Zurich Stage 4 — source-backed partial repair

Reviewed 2026-12-20 by codex-all-schools-s34-1219. Current accepted-evidence result: **FAIL, one unresolved PI-year (Ender Konukoglu, 2018)**. Ten of the eleven gap years affecting seven PIs have new exact source support. Six PIs are settled by this repair; the remaining PI has 2020 proved and 2018 open.

| PI | New proved years | Remaining target years |
| --- | --- | --- |
| Helmut Bölcskei |2018,2020 |none |
| Joachim Buhmann |2017,2020 |none |
| Benjamin Grewe |2018,2020 |none |
| Ender Konukoglu |2020 |2018 |
| Zhendong Su |2020 |none |
| Taekwang Jang |2020 |none |
| Daniel Razansky |2020 |none |

Every new `gap_year_evidence` item has its original public URL, original SHA-256, literal quotation, original observation date, exact `proves_years` and review attribution. The contemporaneous department/profile captures prove only their own calendar year (D-0148(3)/D-0149). Buhmann's own official CV explicitly states professor-rank employment since October 2003 on a 2022 capture, covering 2017 (D-0151(1)). Grewe's own biography gives professor-rank employment 10/2016-present at ETH Zurich/UZH, covering 2018; its assistant/associate labels are preserved without inventing a promotion date.

The existing uncommitted 43-record period extraction and 69-row gap file in the main checkout are preserved and were not staged. The proposal validation uses committed reviewed inputs only, excluding those uncommitted files: native findings fall from 7 to 1. No board appointment decision date is treated as an effective employment date; no unspecified end is expanded to 2026; no new broad period or searched-no-source mark is added. Old interpolation records remain historical provenance and do not establish the new closures.

Ender’s 2018 case stays open. Local retained captures, existing ladder branches, current original profile/JSON and public source searches were inspected. A linked client asset and a discovered 2018 welcome PDF returned 404. A catalog record advertised a downloaded paper but its named ETH and CMU local objects were absent; no paper text or biography was inferred from that metadata. Appointment announcements from 2016 and a later promotion are points, not a span that can fill2018. Further source-ladder work remains required; two exhausted rounds are not claimed.

The full source receipts and before/after validation are in `reports/schools/all-schools-s34-20261219/ETHZ-SOURCE-REPAIR.json`; original retained capture stores remain private. The current school progress table must keep Stage 4 open until the last PI-year is evidenced.

## Preserved earlier report

# ETH Zurich stage 4

## Source ladder (D-0143, 2026-12-11)

Gate 4 before: 51 open PIs, all "department-year gap (D-0080 interpolation)". After: 45 open.

Department-years worked:
- D-INFK 2020 (24 PIs): CLOSED. The professors list pages of 2020 are script shells, but the D-INFK "People A-Z" page captured 2020-09-24 names each PI as "Surname, First, Prof. Dr." (kind department_page_same_year). Six PIs (Krause, Vechev, Coros, Ghaffari, Holz, Paterson) are fully closed; the others stay open for 2017.
- D-ITET 2021 (21 PIs): CLOSED by the German copy of the professors roster (ee.ethz.ch/de/departement/professoren.html, 2021-01-21; kind department_roster_other_copy).
- D-ITET 2020 (21 PIs): CLOSED by four D-ITET research-area pages captured 2020-07-14, 2020-07-27, 2020-09-02 and 2020-09-05, each listing "Prof. Name: Laboratory" (kind department_page_same_year).
- D-ITET 2018 (21 PIs): OPEN. CDX for the faculty, professors, de/departement, people-a-z, research and person-detail URLs shows no 2018 capture; nothing in either capture store.
- D-INFK 2017 (about 30 PIs): OPEN. CDX shows only the emeriti page (2017-06-11) and person-detail pages of other people; no professors list, people.html or people-atoz.html in 2017.

Partial closures sit in `gap_year_evidence` on each PI with `unproven_years` holding only the open year, and in the PI's override period evidence (proves_years). Not reachable: the ETH Research Collection (blocked, D-0141); Vorlesungsverzeichnis and Jahresbericht were not tried (no dated per-department professor lists found in the stores, and the Wayback slot returned repeated 503s/very slow answers today).

Still UNRESOLVED (45): ITET PIs for 2018 (Benini, Doerfler, Goeksel, Hahnloser, Huang, Hug, Kozerke, Lapidoth, Leuthold, Loeliger, Luisier, Lygeros, Pruessmann, Stampanoni, Stephan, Thiele, Van Gool, Vanbever, Wattenhofer, Wittneben, Kamgarpour) and INFK PIs for 2017 (24 listed in the gate).

## Source ladder round 2 (D-0143, 2026-12-11)

Gate 4 before: 45 open PIs (21 ITET missing 2018, 24 INFK missing 2017). After: 24 open. 21 PIs closed.

Untried sources, in the order given:
1. ETH course catalogue (vvz.ethz.ch, also vorlesungen.ethz.ch, www.vvz.ethz.ch): NOT USABLE. robots.txt answers 403 to the kit on every host name, and the kit's robots check refuses the path. Search engines show the catalogue has dated per-semester lecturer pages (HS2017, FS2018, HS2018), so this is the most useful remaining source if the owner approves it (see owner decisions in the report).
2. ETH annual reports (Geschaeftsbericht 2017 and 2018, PDF, stored in schools/ethz/raw/school-captures.sqlite table live; text read with pdftotext because the kit does not parse PDFs). They have no per-department professor list, but the honours chapters name "Prof. Dr. X, D-INFK" or "D-ITET" for the report year. No D-ITET or D-INFK department annual report was found.
3. Dated ETH and department news and group pages, and group course/report pages that print a semester or year.

Closed (evidence in `gap_year_evidence` and in each PI's override period; kind in brackets):
- INFK 2017 from the Geschaeftsbericht 2017 honours chapter (annual_report, edition 2018-06-18): Hilliges, Hromkovic, Perrig, Sorkine-Hornung, Mutlu, Markus Gross.
- INFK 2017 from the D-INFK Information Security Group page for Autumn semester 2017 "Lecturer: Prof. David Basin, Prof. Srdjan Capkun, Prof. Adrian Perrig" (unit_page_capture): Basin, Capkun.
- INFK 2017 from the CADMO Algorithms Lab HS2017 page "Lecturers Prof. Angelika Steger, Prof. Emo Welzl, Prof. Peter Widmayer" (unit_page_capture): Steger, Widmayer.
- INFK 2017 from the Welzl group Activity Report 2017 (Departement Informatik, "Professors: Fukuda, Gaertner, Welzl") (annual_report): Welzl, Gaertner.
- INFK 2017 from the Distributed Systems HS2017 course page "Prof. Dr. Friedemann Mattern, Prof. Dr. Roger Wattenhofer" (unit_page_capture): Mattern.
- INFK 2017 from the D-INFK news channel 2017-04-02 "Ce Zhang joined ... as a Tenure Track Assistant Professor" (news_item): Zhang.
- ITET 2018 from the Geschaeftsbericht 2018 Auszeichnungen chapter (annual_report, edition 2019-04-05): Lygeros (ERC grant), Leuthold (Doron Prize).
- ITET 2018 from the ETH news blog 2018-03-12 "by Prof. Gabriela Hug" (news_item): Hug.
- ITET 2018 from the D-ITET news channel 2018-02-05 (Prof. Klaas Enno Stephan new Deputy Head of Department) (news_item): Stephan.
- ITET 2018 from the DISCO Discrete Event Systems HS 2018 page "Lecture by Prof. Lothar Thiele, Prof. Laurent Vanbever, and Prof. Roger Wattenhofer ... starting 20.09.2018" (unit_page_capture): Thiele, Vanbever, Wattenhofer.

Caveats on the evidence: (a) the course and group pages were read live through the kit (a past-semester page that is still online), not from a dated capture, so `observed` is the semester date the page prints, not a fetch date; (b) the kit cannot extract PDF text, so a quote check against the stored text of an annual-report PDF needs pdftotext on the stored bytes.

Still UNRESOLVED (24). ITET 2018: Benini, Doerfler, Goeksel, Hahnloser, Huang, Kozerke, Lapidoth, Loeliger, Luisier, Pruessmann, Stampanoni, Van Gool, Wittneben, Kamgarpour. INFK 2017: Alonso, T. Gross, Hofmann, Maurer, Mueller, Norrie, Pollefeys, Pueschel, Roscoe, Raetsch. Each had its catalogue entry (only in the barred vvz) as the likely proof; no other dated source naming them was found.

## Source ladder round 3: dated news items (D-0143, D-0151, 2026-12-11)

Gate 4 open: 24 before, 20 after (10 ITET 2018, 9 INFK 2017, plus see list below).

Found: the D-ITET and D-INFK news channels have year and month index pages (ee.ethz.ch/news-and-events/d-itet-news-channel/2018/MM.html,
inf.ethz.ch/news-and-events/spotlights/infk-news-channel/2017/MM.html; robots 404 = no rules). All 71 item pages of the two channels in the gap
years were read, plus the 10 ETH-News items shown on each of the 24 monthly index pages of 2017 and 2018.
Closed (kind `news_item`, in `gap_year_evidence` and the period evidence; the item's own date printed on the page is `observed`):
- Benini 2018: 2018-03-16 "Prof. Luca Benini from the IIS won the best paper award at SAS 2018".
- Kozerke 2018: 2018-05-25 "Prof. Sebastian Kozerke was named Fellow of the Society of Cardiovascular Magnetic Resonance".
- Huang 2018: 2018-09-19 "Analog and Mixed-Signal Design Group of Prof. Qiuting Huang".
- Rätsch 2017: 2017-04-04 "We welcome you to ETH, Prof. Rätsch" (INFK news channel).

Still UNRESOLVED: ITET 2018: Dörfler, Göksel, Hahnloser, Lapidoth, Loeliger, Luisier, Pruessmann, Stampanoni, Van Gool, Wittneben, Kamgarpour.
INFK 2017: Alonso, T. Gross, Hofmann, Maurer, Mueller, Norrie, Pollefeys, Pueschel, Roscoe. No channel item or ETH-News item in the first-page sample names them with Prof. in the gap year
(Stampanoni's only item is 2017-09 "appointments", not 2018). Moser's lecture archive (moser-isi.ethz.ch) lists IT2 "jointly with Prof. Amos Lapidoth" for 2017 and 2019 but not 2018.
Course pages named by web search (people.ee.ethz.ch/~rs/, old.control.ee.ethz.ch/lectures.html) answer 404 or are not fetchable through the kit.
Wayback of vvz lecturer pages: one exact CDX query (dozent.view, dozide 10034378, 2018S) returned 0 rows; see report for the prefix query result.
Not reachable: vvz.ethz.ch live (robots 403), research-collection (D-0141 block).

## Source ladder round 4: own and official career spans (D-0151, D-0189 rung 1, 2026-12-17)

Gate 4 open: 20 before (11 D-ITET 2018, 9 D-INFK 2017), 0 after: 15 closed by a source, 5 closed as SEARCHED_NO_SOURCE (D-0191).

Sources read this round (stored in schools/ethz/raw/school-captures.sqlite; none from vvz.ethz.ch, orcid or dblp):
- D-ITET and D-INFK person-detail "Curriculum Vitae" sections: Wayback mementos (captures) of 2022-2023, and the live pages rendered with Selenium (js_render, 2026-12-17; the live HTML is a shell without the biography).
- ETH Board press releases (ethrat.ch) on retirements: "currently Full Professor ..., will retire ...; joined/was appointed to his present post in YYYY" (a dated span with rank and an end).
- ETH INFK emeriti page, own group pages (Roscoe, Hofmann, Mueller).

Closed, kind `profile_career_span`, in `gap_year_evidence` (the existing override period is unchanged; `unproven_years` and `why_unproven` removed):
- 2018: Van Gool ("Full Professor at ETH Zurich since the fall of 1998", memento 2023-09-06); Luisier ("Since 2016 ... Associate Professor", memento 2022-10-17); Lapidoth ("full Professor ... since June 1999", live render); Prüssmann ("full Professor for Bioimaging ... since August 2008", live render); Hahnloser ("Since March 1st 2007 ... Full Professor", memento 2022-10-17; joint UZH/ETH chair); Stampanoni ("Associate Professor (2013-2017) and since 2017 Full Professor", memento 2022-10-17); Wittneben (ETH Board 2022-05-19: full professor 2002, retires January 2023); Loeliger (ETH Board 2025-12-04: "appointed to a full professorship in the year 2000", currently Full Professor at D-ITET, retires July 2026).
- 2017: Roscoe ("Full Professor ... at ETH Zurich since 2007", own page); Hofmann ("2014-today Professor, Department of Computer Science, ETH Zürich", own group page); Pollefeys ("Full Professor ... at ETH Zurich since August 2007", memento 2022-07-10); Alonso ("since October 2001 he has been Full Professor", memento 2022-07-09); Norrie (ETH Board 2018-03-08: appointed to her present post in 2002, retires 1 August 2018); Gross (ETH Board 2019-03-08: present post since 1998, retires July 2019); Maurer (ETH Board 2025-03-06: joined as assistant professor in 1992, currently Full Professor, retires July 2025, plus the INFK emeriti page "promoted to Full Professor in 2000"); P. Mueller (own group page headed "Prof. Dr. Peter Müller": head of the group at ETH Zurich since August 2008 and head of the institute 2017 to 2020; weaker, no rank word in the span sentence).

Marked searched_no_source (rounds 4, `gap_ladder` logs each source kind): Doerfler 2018 (profile CV says "is an Associate Professor" without a start year; the ETH Board item of 2019-07-11 is a promotion), Goeksel 2018 (profile page gone, no memento from 2018 on), Pueschel 2017 (official profile has no biography; own site acl.inf.ethz.ch is robots-barred for the kit), Kamgarpour 2018 (only ETH statements are 2021, with a UBC post in parallel; person-detail not found).

Notes: the Wayback prefix CDX for the Goeksel faculty/professors URL form answered 503 repeatedly; the exact-URL query returned no mementos. The computer-vision host cvg.ethz.ch answers 403 to the kit: not worked around. Two rendered URLs (the D-ITET person-detail token of Doerfler and control.ee.ethz.ch/people/profile.florian-doerfler.html) answered 302 on the raw fetch, and the browser followed the same-host redirect; their content gave no evidence and none is cited.

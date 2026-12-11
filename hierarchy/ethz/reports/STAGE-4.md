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

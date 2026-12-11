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

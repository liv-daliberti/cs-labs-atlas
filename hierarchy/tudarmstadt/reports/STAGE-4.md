
## Stage 4 first pass (claude-s4-1217, 2026-12-18, D-0187)
Gate 4 before: 55 open. After: 53, all "no period, listing years []" (census additions on undated or 2026 sources). Those are left to the add-periods round (D-0189, D-0195 to D-0200).
- `periods_school.py` fetch, extract, gaps, extend, truncated and deep ran. Two PIs were closed for their 2018 gap year by dated Wayback captures that name them with a professor title: Dieter Fellner (his own GRIS page, 2018-02-06) and Michael Pradel (his own homepage, 2018-01-29). Each became a bridged period (lower-bound start, no end claimed, `asof` the last evidence). Alejandro Buchmann's 2018 is closed by his extracted period, because his own page says he has been Professor "since 1991".
- The coordinator reviewed every extracted period (`faculty-periods.json`). Five were kept: Buchmann 1991, Gerhard Neumann 2014 ("Assistant Professor at the TU Darmstadt since September 2014"), Thomas Wallis 2021, Michael Schneider 2013-2016 and David Hausheer 2011-2017. One was dropped: Martin Schmitz. The extract had read "Lecture 'Hands-On HCI' at TU Darmstadt (as supervisor of student groups) 2018 - 2021", which is not an appointment. He was admitted on a research basis, so his period goes to the add-periods round (D-0198).
- Note for stage 1/2: Fellner's 2026 listing year comes from the department's "Emeriti" section.

## 2026-12-17 periods for census additions with no listing year (D-0189, D-0195, D-0198, D-0200)

Reviewed periods (`s4_addperiods_20261218`), every start from a stored copy; orcid.org not contacted.

- Own official profile career span (rung 1, D-0151): 18 ETIT professors, start years 2004-2025 (the department's Werdegang lines "seit YYYY Professor", Juniorprofessor and Assistenzprofessur included; Pesavento starts with his 2009 Juniorprofessur).
- Own stored ORCID row (D-0195): Rapp 2010, Giesselmann 2018, Peters 2022, Disser 2016, Schwartz 2014-2021, Emde 2016-2019, Iwaszczuk 2019 (ORCID biography); non-ladder posts: Kundel 2018-2025, Loukrezis 2019-2025, Arul 2017-2019.
- Own page, non-ladder posts: Hück 2020, Späck-Leigsnering 2025 (Kooperationsprofessorin).
- Earliest dated official source (rung 2, lower bound): Fortschrittsbericht 2018 for Jäkel, Ulbrich, Wiemeyer, Winner, Schäfer, Stock-Homburg, Stab, Daxenberger (2018); the 2022-01-21 ETIT professorships capture for Boine-Frankenheim and Zoubir (2022); a 2021 Wayback staff page for Wickert; Krahmer 2026 (profile line without rank word).
- Wayback additions: Ralf Elbert 2024 (earliest capture of his department staff page, rung 2), Martin Otto 2016 (earliest capture of his own page, rung 2), Meike Hatzel 2026 (rung 3: her page's Wayback captures of 2023 and 2025 still say PostDoc, so the 2026 statement is the earliest dated one, D-0199).
- More Wayback additions: Seyfarth 2022 and Schweitzer 2021 (earliest captures, rung 2); Meuser, Tatarenko and Seleznova 2026 (research-basis group leaders, rung 3: the exact profile URLs have no Wayback capture, so our capture of the official page is the earliest dated source, D-0199).

## 2026-12-18 round 6: no-listing-year PIs (D-0189, D-0198)

- Bastian Bloessl 2019: his own resume page, read live through the kit (the page was not stored before): "2019 - now Junior Research Group Leader, Secure Mobile Networking Lab, TU Darmstadt" (research-basis group leader, D-0198).
- Martin Schmitz 2019-2022: own page, Working Experience line "Postdoctoral Researcher & Head of HCI group at TU Darmstadt Jan. 2019 - Apr. 2022" (research basis, D-0198; the earlier note that the page gave no year was wrong). He is now at the University of Koblenz, so the period ends 2022 (D-0148).

# Technische Universität Darmstadt (tudarmstadt), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/tudarmstadt-s1` (not landed). Gate: `atlas stage-gate tudarmstadt 0 1` **pass** (1 department, 4 reviewed gap years, `roster_years_open` 1 = 2018).

## Departments and slots
- One department, INF (Fachbereich Informatik, FB 20). ETIT and CCS are affiliated units (stage 2).
- Slot `INF professors` (kind main), three URL eras, format `tudarmstadt_inf_any` (dispatches three templates):
  - 2016-2017: `www.informatik.tu-darmstadt.de/de/fachbereich/professuren-und-gruppenleitungen/` (TYPO3; one block per category: Professuren, Juniorprofessuren, Kooperationsprofessuren, Honorarprofessoren, Professorale Zweitmitglieder, Nachwuchsgruppen, Gruppenleitungen, Emeriti). Archived 2016H1 and 2017H2 only. Found from the 2016-06 /de/fachbereich/ capture's menu.
  - 2018-2025-03: `.../fb20/organisation_fb20/professuren_und_gruppenleitungen/index.de.jsp` (JSP; 2019-2020 table with category rows, from 2021-04 one A-Z table). First capture 2019-05-18; the 2018-06 homepage already links it.
  - 2025-03-24 on: `.../fb20/professuren_und_gruppenleitungen/index.de.jsp` (same A-Z template).
  - The 2021+ list prints no category (emeriti included, only 'Prof. Dr.' shown); rank is settled at stage 2 (owner-confirmed).
- Slot `INF staff directory` (kind main), `.../de/fachbereich/personen/`, format `tudarmstadt_inf_personen_professors`: the 2016-17 all-staff A-Z directory; only professor-titled entries are kept. It gives a PARTIAL roster for 2016H2.
- Formats and fixtures: tools/listing_formats.py (`tudarmstadt_*`), tests/test_tudarmstadt_listing_formats.py, fixtures cut from stored captures 20170702, 20190518, 20250424 and the directory captures 20160409, 20170702. No paged captures (`is_paged` false). Zero truncated titles. Titles are the page's own German words; the 2016-17 quotes are the printed 'Family, Prof. Dr. Given' line plus the category heading.

## Captures and rows
- Chain: 32813709-32813714 (link 1 completed the plan, later links no-ops); link 32814379 added the staff-directory slot. `plan_fetch.py tudarmstadt --check`: 0 unplanned slot-halves.
- `listing_rows.py tudarmstadt`: 1,307 rows, 123 distinct people (INF); all entries have quotes.
- Distinct people per capture half (professors slot): 2016H1 56; 2017H2 57; 2019H1 67; 2019H2 64; 2020H2 62; 2021H1 65; 2021H2 67; 2022H1 66; 2022H2 67; 2023H1 69; 2023H2 70; 2024H1 76; 2024H2 75; 2025H1 77; 2025H2 80; 2026H1 78; 2026H2 79. Staff directory (professors only): 2016H1, 2016H2 (partial), 2017H2 (40).

## Open half-years (ladder steps 1-5, owner rule 2026-12-10)
- **2016H2: partial** via the staff directory (2016-09-09; professors with printed titles, no category split).
- **2017H1: UNRESOLVED.** No capture of either 2016-17 URL in 2017H1.
- **2018H1, 2018H2: UNRESOLVED.** No 200 capture of the JSP professors list (.de.jsp, .en.jsp, directory form) before 2019-05; organisation_fb20/index, dekanat and profil pages archived only from 2019-2021; fb20 homepage 2018 holds no professor list.
- **2020H1: UNRESOLVED.** Captures 2019H1, 2019H2, 2020H2 only.
- Not done: step 3 (FB 20 Jahresbericht, Personal- und Vorlesungsverzeichnis: PDFs/dated editions need tooling) and step 5 (about 45 profile URLs, one CDX query each, then per-profile fetches). The Dekanat staff database (dekanat.informatik.tu-darmstadt.de/personen/liste.php) is archived from 2021-04 only and sits behind SSO links.

## Robots
All five stage-0 hosts are `live`, robots allowed, no AI-crawler group (D-0141 changes nothing). Wayback access went through the project kit only.

## Owner questions
1. Run step 5 (profile pages) for 2017H1, 2018, 2020H1? About 45 CDX queries plus fetches and a new format; recommend yes only if owner wants these half-years; otherwise keep them open.

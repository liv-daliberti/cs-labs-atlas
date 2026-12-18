# Imperial: stage 4 notes

## Periods for PIs with no listing year (D-0189, 2026-12-17)

37 PIs were admitted into the census on undated or 2026 sources (mostly self-entered ORCID rows, which are not an
appointment statement) and had "no period, listing years []". `hierarchy/imperial/reviewed/census-overrides-school.json`
now carries a reviewed period (`s4_addperiods_20261217`) for 23 of them. `faculty-periods.json` was not touched.

- Source: the PI's own staff profile at www.imperial.ac.uk/people/<slug>, Wayback `id_` captures stored by the kit in
  `schools/imperial/raw/school-captures.sqlite`; the earliest capture per slug came from one CDX prefix index of
  /people/ (2016-2026).
- Rank rule used: UK Lecturer, Senior Lecturer and Reader (and Chair/Professor) count as faculty ranks, the D-0005 equivalents.
  Research Fellow, Royal Society University Research Fellow, casual, visiting and part-time teaching titles do not.
- Kinds: 3 explicit_appointment_statement (Muhle-Karbe 2019, Zhe Liu 2019, Chindelevitch 2020), 1 profile_career_span
  (Yetisen 2018), 19 earliest_dated_official_profile (lower bounds, start = capture year).
- Not used: ORCID rows; profile pages that show Research Fellow (Rodriguez-Manzano 2017 and 2019, Giannarou 2016,
  Mylvaganam 2016-17) were not counted, the period starts at the first faculty-rank capture.
- Wrong-person guard: a.angeloudis06 is a different person (Athanasios Angeloudis); Panagiotis Angeloudis uses p.angeloudis.

Open (14), each with `why_no_period` in the overrides file: Dandan Zhang, Eleonora Giunchiglia, Geoffrey Li, Guang Yang,
Rolandos Alexandros Potamias, Jose Escribano Macias, Eiman Kanjo, Thulasi Mylvaganam (no usable archived profile or only
Research Fellow captures); Cosmin Badea (part-time / casual teaching titles); Colin Bicknell (Clinical Senior Lecturer since
2009, rank class is for the owner to rule); Fabrizio Russo, Jonathan Passerat-Palmbach, Ovidiu Serban, Shamsuddeen Hassan
Muhammad (research fellows, not faculty ranks).

Gate 4 (worktree): 37 open before, 14 open after.

## Rulings D-0195/D-0196 applied (2026-12-17)

Gate 4 before: 14 open. After: 5 open.

- D-0196, Colin Bicknell: his own staff profile (memento 2016-03-23) states "Clinical Senior Lecturer ... Imperial College London, Jan 2009 -present"; a Clinical Senior Lecturer is a faculty rank, so a period starts 2009 (kind profile_career_span, no end).
- D-0195, 8 PIs: period start from the PI's own ORCID employment row (Imperial College London, a faculty rank, a start year), read only from the copies stored in `schools/imperial/raw/school-captures.sqlite` (live table, affiliationGroups.json; orcid.org not contacted). Evidence quotes the role title, with the json pointer of the row. Starts are self-entered lower bounds, no end: Geoffrey Li 2020 (Professor, Chair), Thulasi Mylvaganam 2017 (Lecturer; her 2016-17 profile captures show Research Fellow, consistent), Jose Escribano Macias 2023 (Assistant Professor), Dandan Zhang 2023, Guang Yang 2023 (Associate Professor; the Imperial row, not his earlier St George's or postdoc rows), Eiman Kanjo 2023 (Professor), Eleonora Giunchiglia 2024, Rolandos Alexandros Potamias 2025 (Assistant Professor).
- Left open (5): Fabrizio Russo, Jonathan Passerat-Palmbach, Ovidiu Serban, Shamsuddeen Hassan Muhammad are research fellows (D-0196 excludes them) with no faculty row in their stored ORCID copies. Cosmin Badea: his ORCID rows say Lecturer from 2019-10/2021-10 but his own dated profile shows casual and part-time teaching titles in 2021-2024; the contradiction is recorded in `why_no_period` and the owner should rule.

## 2026-12-17 research-basis periods (D-0198)

Task IMPERIAL-S4ADD4-1217, branch agent/imperial-s4add4 (built from main 190fc0def). Periods over the admitted research-fellow post for census rank 'research' PIs:

| PI | period | source |
|---|---|---|
| Jonathan Passerat-Palmbach | 2014- | own stored ORCID row, Research Fellow, Computing, Imperial College London, start 2014 |
| Shamsuddeen Hassan Muhammad | 2024- | own stored ORCID row, 'Advanced Research fello' (as entered), Computer Science, start 2024 |
| Fabrizio Russo | 2026- | own CV (linked from his homepage), 'Research Fellow (AI), Imperial Policy Forum, Full-time: Sep 2026-present'; his earlier Research Associate years are not the fellowship post |

Left open: Ovidiu Șerban (ORCID Imperial row has no role or year; homepage undated; `why_no_period` updated). Cosmin Badea not touched.

## Last item: Ovidiu Serban period (2026-12-17, D-0187, D-0198)

Wayback history through the kit (shared slot): his Imperial profile (imperial.ac.uk/people/o.serban) has captures from 2019-02-03; that first one says "Research Associate" at the Institute for Security Science and Technology (not the admitted post), the 2019-11-08 capture says "Research Fellow in Intelligent Data Processing and Curation" (Faculty of Engineering, Department of Computing; summary: Research Fellow at the Data Science Institute), and 2020-11-01 and 2022-01-26 repeat it. His homepage history (ovidiu.roboslang.org, captures 2016-2026) was read at 2016 (Cambridge postdoc) and has no dated Imperial post. Period written over the admitted research post: start 2019 (kind earliest_dated_official_profile, lower bound; captures 2019-03 to 2019-10 not read, so the start may be earlier in 2019 but not before 2019-02), end open. The D-0199 rung 3 was not needed.

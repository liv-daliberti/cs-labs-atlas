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

# NC State onboarding, stage 1 (sources and captures) - 2026-12-10

## Sources and eras

Five departments with full roster sources (charter `schools/ncsu.toml`; formats `ncsu_*` in `tools/listing_formats.py`, fixtures in `tests/test_ncsu_listing_formats.py`, 13 tests).

| dept | eras | formats |
|---|---|---|
| CS | csc.ncsu.edu/directories/faculty.php to 2025-06; /group/faculty/ from 2025-07. 2017-18: eight per-rank category pages (All Faculty prints no titles); 2026H1: Graduate Catalog edition | ncsu_cs_any, ncsu_cs_category_table, ncsu_catalog_faculty |
| ECE | www.ece.ncsu.edu/people/ to 2018-06; ece.ncsu.edu/faculty/ after | ncsu_ece_any |
| STAT | www.stat.ncsu.edu/people/faculty.php (alphabetical page_group slots G-H, I-N, O-S, T-Z 2016-2019H1); statistics.sciences.ncsu.edu/people/ 2019H2-2020, /group/faculty/ 2021-; Graduate Catalog 2025H2 | ncsu_stat_any, ncsu_catalog_faculty |
| ISE | ise.ncsu.edu/directory/ from 2017; catalog 2025H2-2026H1; /faculty-and-staff/ 2026H2 | ncsu_ise_any, ncsu_catalog_faculty |
| IAA | analytics.ncsu.edu/?page_id=3, live /group/faculty/ supplement (7 entries, `hierarchy/ncsu/reviewed/live-listing-sources.json`) | ncsu_iaa_any |

Names: a leading "Dr." and trailing ", Ph.D." are stripped from `name_listed`; "Last, First" forms stay as printed (reordering breaks the row-quote check).

## Rows and gate

`tools/listing_rows.py ncsu`: 6,759 rows; people CS 265, ECE 234, IAA 66, ISE 172, STAT 182; 36 entries without a quote (catalog entries whose title is a group heading; not investigated further).
Distinct people per year (before the Dr. strip): ISE 2017 71 .. 2024 86, 2025 115, 2026 113 (2025- include catalog graduate faculty); STAT 2025 104 (catalog); IAA 2026 8.
Captures: Phase A Slurm 32812336-41; chains 32816576-78 and 32820024-26, 32820028-31 (all ended). `plan_fetch --check`: 0 unplanned slot-halves.

Gate (`stage_gate.py ncsu 0 1 --json --record`, run on an overlay):
```
{"stage": 0, "gate": "pass", "open": 0, "hosts": 9, "snapshot_works": 213721}
{"stage": 1, "gate": "pass", "open": 0, "departments": 5, "reviewed_gap_years": 1, "roster_years_open": 1, ISE open: "2016: nocapture"}
```

## Robots

Archived (D-0141) robots.txt reads: www.stat.ncsu.edu 2016, 2018, 2019 (2017 capture is an empty 302); www.ece.ncsu.edu 2016-2026; catalog.ncsu.edu 2016-2019, 2025, 2026. None names an AI crawler. catalog.ncsu.edu disallows `/archives/` for `*` only, so those paths are read through Wayback only. Live probes: CS /group/faculty/, ISE /faculty-and-staff/, IAA /group/faculty/.

## Ladder log (no accepted gaps)

| half | status | ladder |
|---|---|---|
| STAT G-H, I-N 2016H1 | PARTIAL | 1 no capture of any URL variant (bare, www, www4, http, https; earliest 2016H2). 2 www.stat /people/ 2016H1 is a role-holders page, not a roster. 3-5 catalog/profile not reached. Counts stand against 2016H2 (O-S and T-Z cover 2016H1). |
| ISE 2016 | UNRESOLVED | 1 CDX empty for ise.ncsu.edu/directory/, www.ise..., /people/faculty/ in 2016. 2 only /people/ page 1 (all people, 2016H2). 3 no catalog capture before 2020H2. 4 none. 5 not run. |
| ISE 2019H1 | UNRESOLVED as a half | 1 only /directory/ captures are 403 (2019-01-04) and a stub (2019-04-04). Year covered by 2019H2 (84 people); neighbours 2018H2 69. |
| CS 2017-18 | covered | per-rank pages (Lecturers 4, Research 4-5 people) |
| CS 2026H1, STAT 2025H2, ISE 2025H2/2026H1 | covered | Graduate Catalog edition captures |
| ISE 2026H2 | covered | /faculty-and-staff/ 2026-08-08, 82 people |

STAT alphabetical slots after 2019H1 are out of era by listing group (plan rows are artifacts, not gaps).

## Caveats

- CS titles truncated with "...": 11 of 73 (2019H1), 5 (2025H1); 0 in 2016 and from 2025H2.
- No emeritus slots for ECE or STAT (coordinator accepted).
- Catalog-derived rows list broader graduate faculty than the department pages (STAT 2025 104, ISE 2025 115).

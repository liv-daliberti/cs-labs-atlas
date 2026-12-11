# TU Wien (tuwien) stage 1: faculty listings

Worker `claude-tuwien-s1-1210`, branch `agent/tuwien-s1`, 2026-12-10. Gates: `stage-gate tuwien 0 1` pass (0 open; 3 departments; 24 reviewed gap-year entries).

## Departments, slots, eras, formats
| Dept | Slot(s) | URL eras | Format | Fixtures |
|---|---|---|---|---|
| INF Informatics (full) | INF professors | www.informatik.tuwien.ac.at/fakultaet/professorinnen 2016-2019H1; informatics.tuwien.ac.at/people/professors 2019H2-2026 | `tuwien_inf_any` (dispatch: old table, w18 cards incl. the 2019H2 `w18-media-person` class) | tests/test_tuwien_listing_formats.py (6 tests, real captures 2016/2018/2019/2020/2024) |
| ECE ETIT (affiliated) | 8 live slots `ETIT <inst> team` (BME, E354, FKE, ICT, INES, ISAS, MPEI, Photonik) | www.tuwien.at/en/etit/<inst>/team, 2026H2 only | `tuwien_wp_team` | tests/test_tuwien_wp_team_format.py (4 tests, live pages 2026-12-10) |
| MATH MG (affiliated) | 10 live slots `MG <inst> team` (ASC, DMG, GEO, SWM astat/cstat/econ/eos/fam/proba/vador) | www.tuwien.at/en/mg/..., 2026H2 only | `tuwien_wp_team` | same |

Stage 0's INF url (/people/) was only the intro page; the roster is /people/professors. `tuwien_wp_team` keeps faculty ranks only (Prof., Professor, Privatdozent; drops assistants, senior scientists, staff, students, and emeritus/retired/former/guest professors).
Live pages enter through `hierarchy/tuwien/reviewed/live-listing-sources.json` (15 sources, 80 entries, each page hash-checked against the saved HTTP 200 body; www.tuwien.at robots read live: generic disallow only, Crawl-delay 2 kept).

## Capture chain
Links 32816051-32816056, INF re-runs 32819012 and 32819216, ETIT/MG slot planning 32819877 (time limit) and 32820989 (complete). `plan_fetch --check`: 0 unplanned slot-halves.

## Rows (listing_rows, overlay root so the branch manifest is read)
1918 rows; people INF 146, ECE 22, MATH 60. INF people per half-year: 2016 67; 2017-2019H1 76; 2019H2 78; 2020H2 86; 2021 89/92; 2022 91/93; 2023H1 98, 2023H2 77; 2024 95/101; 2025 101/99; 2026 109/109. Entries without a quote: 0 (7 before: the 2016-2019H1 row "Truong Hong-Linh" printed its names in address-book spans; format fixed with a fixture).

## Open years (UNRESOLVED, none accepted)
- INF 2020H1: no archived roster page. /people/*, /honoraries etc. first archived 2020H2; old host ends 2019H2; institute pages e191, e192 have no 2020H1 capture, e193/e194 (2020H1 captures) hold navigation only; unit pages e193-01 and e194-01 first archived 2020H2. Ladder in the charter `listing_gaps`.
- INF 2023H2: the 2023-10-01 capture is a variant listing only the 77 active professors (no Retired, Emerit., Honorary sections that 2023H1 and 2024H1 hold); no pager or truncation. Partial for those categories; 2023H1 covers the year.
- ECE and MATH, every half-year 2016H1-2026H1: UNRESOLVED, entered in `listing_gaps` with the availability ladder and "per-institute archived build queued (coordinator 2026-12-10)". The 2022-2024H1 hole and institute E370 are in that queue.
- ECE 2026H2: live pages cover 6 of 8 institutes. FKE: its members page is only a link into the TISS phone book (not used); INES: no team page (labs on a separate eselab host). MATH 2026H2: covers 9 of 10 units; SWM proba has no team page. The 2026 group therefore stays open.

## Institute membership and CS relevance
- ETIT: bme (biomedical), e354 (electrodynamics, microwave), fke (fundamentals and theory), ict (Institute of Computer Technology, CS-related), ines (energy systems), isas (sensor and actuator systems), mpei (power electronics), photonik. Only ICT is CS-related.
- MG: asc (analysis and scientific computing, CS-adjacent), dmg (discrete mathematics and geometry, CS-adjacent: combinatorics, logic), geo (geodesy and geoinformation), swm (statistics and mathematical methods in economics; units astat, cstat (computational statistics), econ, eos, fam (financial and actuarial mathematics), proba, vador). Both departments stay affiliated.

## TISS
TISS address-book and institute pages were sampled (1-17 captures each): not a per-year source. All probe rows (cdx, captures, live, robots for tiss.tuwien.ac.at) and the `tuwien_tiss/` scratch directory were purged; no phone-book page, email or phone number was kept.

## Robots reads
Live: informatics.tuwien.ac.at (empty), www.tuwien.at (generic only, Crawl-delay 2). Archived (hosts actually used): www.informatik.tuwien.ac.at 2016-2019 and informatics.tuwien.ac.at 2020, 2023, 2026, all empty. No group names our crawler.

## Caveats
Live team pages are the institutes' own lists; completeness could not be cross-checked against a second source. Emeritus/retired professors are excluded from the live rows.

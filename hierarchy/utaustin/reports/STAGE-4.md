# utaustin stage 4

Gate 4 lists PIs whose census span has years no dated source names (D-0143: gaps are never accepted).

## Source ladder (D-0143, 2026-12-11)

Worker claude-utaustin-s4l-1211, task UTAUSTIN-S4L-1210. Baseline: 17 UNRESOLVED PIs, 78 PI-years. After: 17 PIs, 51 PI-years still open; 27 PI-years closed with dated evidence. No PI is fully closed, so the gate list is unchanged (see "Gate mechanics").

### What found evidence (step 3, dated official publication)
The UT Austin catalog site keeps annual faculty pages per college for past editions, fetched live (catalog.utexas.edu is a live host in the charter; robots allow): `https://catalog.utexas.edu/archive/<YYYY-YY>/undergraduate/<college>/faculty/`. Each entry prints name, rank, department and degree. The undergraduate catalog is a two-year publication, and the archive has faculty pages only for editions 2016-17, 2018-19, 2020-21, 2022-23 and 2024-25 (2017-18, 2019-20, 2021-22, 2023-24 and 2025-26 answer 404). Following the brief, edition YYYY-YY counts as year YYYY only. So every closed year is an even year; odd years have no edition. All sha256 values are in schools/utaustin/raw/school-captures.sqlite (table live) and were fetched 2026-12-11.

Each closed year is recorded in the PI's `ladder_year_proofs` (url, sha256, quote, observed, kind official_catalog, proves_years) and in `gap_ladder`.

Name variants accepted on a same-degree, same-unit basis (recorded in the PI's evidence note): Efstathios Tompaidis (Stathis Tompaidis, Finance/IROM, PhD UT Austin 1994), Samuel C Watkins (S. Craig Watkins, Radio-TV-Film), Jon I Tamir, Xuexin Wei (Neuroscience), Gina Chen (Gina M. Masullo; same Syracuse 2012 PhD as the 2026 row), Atlas Wang (Zhangyang Wang, ECE, PhD UIUC 2016).

### Closed and still open
| PI | closed | still open |
|---|---|---|
| Junyi Jessy Li | none | [2019, 2021, 2022, 2023, 2024, 2025] |
| Ross Baldick | none | [2020] |
| Derek Chiou | none | [2019, 2020] |
| Jonathan I. Tamir | [2022, 2024] | [2021, 2023, 2025] |
| Jingyi Chen | [2020, 2022, 2024] | [2019, 2021, 2023, 2025] |
| Xue-Xin Wei | [2022] | [2021, 2023] |
| Stathis Tompaidis | [2018, 2020, 2022, 2024] | [2017, 2019, 2021, 2023, 2025] |
| S. Craig Watkins | [2018, 2020, 2022, 2024] | [2017, 2019, 2021, 2023, 2025] |
| Alex Q. Huang | none | [2019, 2020] |
| Bo Zhao | none | [2023] |
| Gina M. Masullo | [2018, 2022] | [2017, 2019, 2020, 2021, 2023] |
| Jacek Gwizdka | [2022, 2024] | [2021, 2023] |
| K. Suzanne Barber | [2018, 2022, 2024] | [2017, 2019, 2021, 2023, 2025] |
| Min Liu | [2018, 2020, 2022, 2024] | [2017, 2019, 2021, 2023, 2025] |
| Vijay Janapa Reddi | none | [2019, 2020] |
| Zhangyang Wang | [2024] | [2025] |
| Zheng Wang | none | [2017] |

### Not used (reported)
- Adjunct rows: Derek Chiou 2020 and Vijay Janapa Reddi 2020 appear in the 2020-21 engineering page as "Adjunct Associate Professor" (Reddi also 2022-23). Not a ladder title, so those years stay open.
- Ross Baldick is absent from the 2020-21 engineering page (printed in 2016-17 and 2018-19); Alex Q. Huang and Zheng Wang, Junyi Jessy Li (2020 onward), Bo Zhao (2023) are not printed in any edition that covers a gap year.
- Graduate catalog field pages (`/archive/2019-20/graduate/...`, `/archive/2021-22/graduate/fields-of-study/...`) list the graduate faculty and Graduate Studies Committee by name only, with no rank, so they do not prove a professor title and were not used. They would reach the odd years 2019 and 2021 if the owner accepts name-only graduate-faculty membership.
- ece/oden/ae/liberalarts hosts are live-only in the charter: no archived roster for odd years. cs.utexas.edu rosters in the store were already read by the census.

### Gate mechanics
`stage_gate.period_basis` needs `unproven_years` to be a superset of the remaining gaps and only reads closed years from the derived deep-gap-evidence file, so a partial closure cannot lower the gate list. `unproven_years` therefore still lists every original gap year; `unproven_years_open` lists the years truly open. A reader of the gate output must subtract `ladder_year_proofs`.

## Source ladder round 2 (D-0143, D-0151, 2026-12-11)

Worker claude-utaustin-s4l2-1211, task UTAUSTIN-S4L2-1211, built on round 1 (agent/utaustin-s4l). Gate 4 open: 17 before, 13 after (4 PIs fully closed, a reviewed `override_period_ladder_utaustin_*` period each; the earlier catalog proofs stay in the period's evidence). Sources fetched live through the kit on 2026-12-11.

### Closed (own CVs and pages with dated spans and rank, D-0151)
| PI | years | source | quote |
|---|---|---|---|
| Junyi Jessy Li | 2019, 2021-2025 | own CV jessyli.com/files/jessyli-cv.pdf | "Assistant Professor, Department of Linguistics 2017 – 2023"; "Associate Professor, Department of Linguistics 2023 – present" |
| Gina M. Masullo | 2017, 2019, 2020, 2021, 2023 | own CVs dated September 2020 (journalism.utexas.edu) and September 2023 (moody.utexas.edu) | "2014 – 2020 Assistant Professor, School of Journalism and Media"; "2020 – Present Associate Professor, School of Journalism and Media" |
| Jacek Gwizdka | 2021, 2023 | own page jacekg.ischool.utexas.edu | "2019 – current: Associate Professor, Department of Information (iSchool)" |
| K. Suzanne Barber | 2017, 2019, 2021, 2023, 2025 | her CV on a UT utdirect download page (written in 2025 or later: it lists a March 2025 committee) | "AT&T Endowed Professor, Electrical and Computer Engineering Department September 2002 - present" |

### Still UNRESOLVED (years unchanged from round 1)
- Tompaidis: the only reachable CV (faculty.mccombs.utexas.edu cv_web.pdf) was generated in September 2014; the 2020 vita host (agder.mccombs) is robots-disallowed.
- Watkins: the only CV found is old ("2009- Associate Professor"); no later dated source.
- Min Liu: her CV (apps.jsg.utexas.edu, "Full Professor ... 2006 to present") is on a host whose robots.txt disallows it, so not fetched.
- Tamir: "From January 2020 to August 2026, I was an assistant professor" sits on wncg.org and users.ece.utexas.edu, both blocked hosts in this store (challenge / 403), never worked around.
- Reddi: his Harvard CV prints "2018/– Adjunct Associate Professor, The University of Texas at Austin" with no end year (D-0146: not a span) and an adjunct title; 2019-2020 stay open.
- Chiou, Huang, Baldick, Zheng Wang, Bo Zhao, Atlas Wang (2025), Jingyi Chen, Xue-Xin Wei: no dated source found beyond round 1; the ECE and AE profile pages are undated.

## Searched-no-source sweep (D-0191, 2026-12-17)

Gate 4 before: 13 open PIs. After (this branch): 0 open; 1 closed with a source, 12 marked `searched_no_source` (2 rounds each; per-year logs in `gap_ladder`).

Closed in the extra round: Min Liu 2017, 2019, 2021, 2023, 2025. Her own CV on `apps.jsg.utexas.edu` (the host's generic robots rule does not bar single-page evidence, D-0106; the live URLs now redirect to the host root) is archived: the capture of 2023-08-03 (CV dated Jan. 2023) and of 2025-12-05 (CV dated Sept. 1, 2025) both print "Full Professor Sept. 1, 2006 - present" at UT Austin (kind `profile_career_span`, D-0151). Both PDFs were fetched through the kit and are in `school-captures.sqlite`.

Marked: Alex Q. Huang 2019-2020; Bo Zhao 2023; Reddi 2019-2020; Zhangyang Wang 2025; Zheng Wang 2017; Baldick 2020; Chiou 2019-2020; Tamir 2021, 2023, 2025; Jingyi Chen 2019, 2021, 2023, 2025; Xue-Xin Wei 2021, 2023; Tompaidis and Watkins 2017, 2019, 2021, 2023, 2025. Tompaidis: all archived copies of his CV (2016-2025) have the September 2014 digest.

Owner decision recorded here: the earlier rounds counted a catalog edition 2018-19 as 2018 only. The edition is in force through August 2019, so counting both calendar years would close the odd years of Chen, Wei, Tamir, Tompaidis, Watkins and Zhangyang Wang (2025) that the 2018-19, 2020-21, 2022-23 and 2024-25 editions print. Not applied here; the marks stand under the current rule.

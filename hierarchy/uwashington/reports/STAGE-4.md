# uwashington stage 4

Gate 4 lists PIs whose census span has years no dated source names (D-0143: gaps are never accepted).

## Source ladder (D-0143, 2026-12-11)

Worker claude-uwashington-s4l-1211, task UWASHINGTON-S4L-1210. Baseline: 15 UNRESOLVED PIs, 23 PI-years. After: 11 PIs (the gate still lists Garbini with all six years; 14 PI-years are truly open), 9 PI-years closed: 4 PIs fully closed (a reviewed `override_period_ladder_uwashington_*` period each) and 5 PI-years of Garbini closed without closing him.

### Closed
| PI | year | source | quote (shortened) |
|---|---|---|---|
| David R. Haynor | 2018 | UW Medicine provider biography on uwmedicine.org (university medical system), capture 2018-04-26; own-page rule D-0148 | "a UW professor of Radiology and Neuroradiology and adjunct professor of Bioengineering" |
| Paul E. Kinahan | 2019 | Bioengineering faculty directory captures 2019-08-16, 2019-10-17, 2019-12-09 (the 2018-12 and 2019 entries) | "Joint Professor of Radiology and Bioengineering" |
| Charlotte P. Lee | 2018 | Information School faculty directory captures 2018-04-25, 05-25, 07-25 (stored but never read as a listing: the census read only 2020 onward) | "Adjunct Associate Professor" |
| David W. McDonald | 2018 | same Information School directory captures | "Adjunct Professor" |
| Joseph L. Garbini | 2019-2023 | Mechanical Engineering faculty finder captures 2019-03-05, 2020-04-16, 2021-02-25, 2022-03-08 (rank field blank, row names the James B. Morrison Endowed Chair, which the 2017 row calls "James Morrison Endowed Professor") and 2023-12-10 (rank Professor) | see ladder_year_proofs |

Lee and McDonald rest on an adjunct title in the Information School; the census already counts that directory as a listing for both in later years (listed_in INFO). Garbini 2019-2022 rest on an endowed chair with the rank field empty (decision for the owner, below). Garbini 2018 stays open.

### Still UNRESOLVED
| PI | years | what was tried |
|---|---|---|
| Beth Kolko, David Ribes, Daniela Rosner, Mark Zachry | 2018 | HCDE faculty roster has no 200 Wayback capture in 2018 under www.hcde.washington.edu/faculty (also :80), hcde.washington.edu/faculty prefix, www.hcde.washington.edu/people, hcde.uw.edu/faculty (4 CDX queries, 0 rows); person pages /kolko /ribes /rosner /zachry /lee /mcdonald: 0 captures in 2018; Information School 2018 directory does not list them |
| Rekha R. Thomas | 2018 | math.washington.edu/people/faculty and prefix /people/ have 0 captures in 2018 (CDX); the earlier reviewed Math biography and ICM pages do not date a 2018 rank |
| Gina-Anne Levow, Shane Steinert-Threlkeld | 2022 | Linguistics faculty list captures of 2022 (20220308, 20220624, 20221001, 20221205, also ?interests=790 and /facultyProfessorsBENDER 2022) and the two people pages are StackPath bot-challenge stubs ("Please Enable Cookies"); never worked around; 232 other 2022 people pages listed by CDX, none a roster |
| Chantel S. Prat | 2022 | same Linguistics 2022 stubs; psych.washington.edu/people 2022: 0 captures |
| Prashanth Rajivan | 2023 | ISE facultyfinder 2023 captures hold page 0 only; ise facultyfinder?page=1 2023: 0 captures |
| Duane Storti | 2018, 2019, 2020, 2023 | ME facultyfinder lists him only on ?page=1/2 in 2021-2022; ?page=1 for 2018-2020: 0 captures; 2023 captures do not include him |
| Joseph L. Garbini | 2018 | no ME roster capture of 2018 (CDX shows 2017 and 2019 on) |

### Catalog dead end (tip said to try it)
The UW General Catalog archive is live (https://www.washington.edu/students/gencat/archive/); editions GenCat2018-20, 2020-22, 2022-24 and 2024-26 were fetched live and pdftotext'd: they carry course lists with instructor surnames only, no faculty rows. Only GenCat2016-18v05 (already used for 2016) prints faculty with degrees. sha256: 1e2fe6bef54c36330793b42a1775bee7cb4f7f9e98c3f9bf997b1f7d10d7cd8b, 1ed41e6e8026ce181a98ce513fb4a16eee155ae7c667418993fdf1729e507ca9, 0bb32dde861ebc5df64f4e4cab27df5fef4ee86f72b42d8c9e6c37f5145853de, d7628db3b31c67662b0f1ddfc0d5798f75243cf91b46db2820d939055a0ff9b2.

### Gate mechanics
`stage_gate.period_basis` needs `unproven_years` to be a superset of the remaining gaps, so PIs with partial closure (Garbini) keep their original list plus `unproven_years_open`.

## Source ladder round 2 (D-0143, D-0151, 2026-12-11)

Worker claude-uwashington-s4l2-1211, task UWASHINGTON-S4L2-1211, built on round 1 (agent/uwashington-s4l). Gate 4 open: 11 before, 7 after (4 PIs closed, 4 PI-years).

### Closed (each a reviewed `override_period_ladder_uwashington_*` period; sources fetched live through the kit on 2026-12-11)
| PI | year | source | quote |
|---|---|---|---|
| Gina-Anne Levow | 2022 | own CV on faculty.washington.edu/levow/cv.htm (career span with rank, D-0151) | "September, 2014- 2025: Associate Professor, Linguistics Department" |
| Shane Steinert-Threlkeld | 2022 | own CV on www.shane.st/cv/ | "Assistant Professor, Linguistics 2019 - 2024" |
| Chantel S. Prat | 2022 | own CV on ilabs.uw.edu/chantel-prat-phd-cv/ (rank at UW in the Psychology department; the LING listing prints "Professor of Psychology", the same title) | "2021 – Present Full Professor, Department of Psychology and Institute for Learning and Brain Sciences, University of Washington, Seattle" |
| Prashanth Rajivan | 2023 | ISE news index (ise.washington.edu/news?page=4), item dated 07/14/2023 (D-0151 dated news item) | "Prof. Prashanth Rajivan Honored with Junior Faculty Award" |

### Still UNRESOLVED
| PI | years | what round 2 tried |
|---|---|---|
| Kolko, Ribes, Rosner, Zachry (HCDE) | 2018 | HCDE news index (live pages 11-17 reach 2021 only; no 2018 items), awards page (names, no rank), department history (joined-in years only, no span), /media/2018 (redirects to the current research-updates page), email newsletters 2018 (404), HCDE profile pages (no span), tat-lab people pages (redirect/404); no own CV found; Wayback CDX queries for 2018 profile pages did not return within the time budget |
| Rekha R. Thomas | 2018 | Math honors page: her entries are Warfield Term Faculty Fellow 2019-2022 and Phelps Professor 2008-2012 (the McKibben-Merner chair 2016-2019 is Toro's); own page says "Warfield Jr. Faculty Fellowship from 2017-2020" (a fellowship span, no rank; owner decision below); Math news archive pages 3-8 hold no 2018 item on her |
| Duane Storti | 2018, 2019, 2020, 2023 | ME profile pages are undated; old research/faculty/storti URL redirects to the profile; no CV found |
| Joseph L. Garbini | 2018 | no new source |

### Not reachable
Wayback CDX (shared slot) did not answer for the HCDE profile pages and the old ME Storti URL inside the budget; it was stopped.

## Takeover round (D-0187, 2026-12-18, claude-s4-1217)

## Source ladder round 3 (D-0143, D-0148, D-0151, 2026-12-18)

Prep by claude-s4-1217 helper on a private copy; base commit in BASE.txt. Gate 4 open: 7 before; 3 after the four own-page closures; 0 after the D-0191 marks below (gate pass). Every closure is a reviewed
`override_period_ladder_uwashington_*` period (start 2016, end null, `reviewed: s4_ladder_20261218`) in the entry's `periods`; `unproven_years` and
`why_unproven` removed; `gap_ladder["2018"]` rewritten as a closed note. The HCDE faculty roster has no 2018 capture, so the closures rest on the PIs' own pages.

### Closed
| PI | year | source | quote | kind |
|---|---|---|---|---|
| Beth Kolko | 2018 | own homepage bethkolko.com, Wayback capture 2018-08-04 (also 2018-01-30, 03-07, 04-24; already in the capture store, never read) | "I hold a position as Professor of Human Centered Design & Engineering at the University of Washington" | profile_capture (D-0148 own page) |
| Rekha R. Thomas | 2018 | own homepage sites.math.washington.edu/~thomas, Wayback capture 2018-05-24 (CDX also lists 06-22, 07-26, 08-31, 10-05) | "Professor of Mathematics & Undergraduate Program Director Robert B. Warfield Jr. Fellow in Mathematics Department of Mathematics, University of Washington" | profile_capture (D-0148 own page) |
| David Ribes | 2018 | own CV page davidribes.com/resume-cv, fetched live through the kit 2026-12-18 | "University of Washington Department of Human Centered Design and Engineering ( HCDE ) Full Professor (2024-) Associate Professor (2015-2023)" | profile_career_span (D-0151) |
| Daniela Rosner | 2018 | own CV PDF faculty.washington.edu/dkrosner/files/rosner_cv_2018.pdf (linked from her page there), fetched live through the kit 2026-12-18 | "2013 - present Assistant Professor, Department of Human Centered Design and Engineering, Unviersity of Washington." | profile_career_span (D-0151) |

Notes. Rosner's CV is undated in its text but lists CHI'18 (April 2018) and the 2018 MIT Press book, so "present" is 2018 or later and the span covers 2018.
The Ribes and Rosner pages are live captures (sha256 in `live` of schools/uwashington/raw/school-captures.sqlite); the PDF text was read with pdftotext and the quote
copied by hand (`pdf: true` check skipped for it; the sha256 is the stored PDF bytes).

### Not closed by a source: D-0191 searched_no_source (rounds 3: 2026-12-11 twice, 2026-12-18)
| PI | years | what round 3 tried |
|---|---|---|
| Mark Zachry | 2018 | own page faculty.washington.edu/zachry/ is a 2008 page ("associate professor", last modified 1/21/2008): proves nothing for 2018; /zachry/cv.pdf and /cv.html 404; HCDE profile and tat-lab page carry no career span; Technical Communication 65(2) 2018 article (Ingenta) is behind a paywall, not used; HCDE 2018 news prefix CDX (see below) |
| Joseph L. Garbini | 2018 | live ME facultyfinder profile is undated; faculty.washington.edu/garbini/ CDX (see below) |
| Duane Storti | 2018, 2019, 2020, 2023 | live ME profile and old research URL redirect (kit refuses to follow redirects without review); depts.washington.edu/mstlab faculty page is Ramulu's lab, no Storti CV; faculty.washington.edu/storti/ CDX (see below) |

Marks written: Zachry 2018; Garbini 2018; Storti 2018, 2019, 2020, 2023 (7 PI-years; `searched_no_source` {years, rounds 3, decision D-0191, note}; the per-year `gap_ladder` logs every source kind). Papers of those PI-years are not admitted (R-PAP-28 does not bridge them).
Unfinished at the end of the prep: three Wayback CDX queries (HCDE news article prefix 2018, faculty.washington.edu/storti/ and /garbini/ for 2018) hit a 503 backoff on the shared slot and were stopped; none is a known own-profile URL of the PI. The coordinator may rerun them before keeping the marks.

### Dead ends (do not repeat)
- HCDE faculty roster 2018: CDX 0 rows (www, bare, :80, hcde.uw.edu, /people); the store's 2017-07-06 and 2019-01-07 captures are the neighbours.
- faculty.washington.edu/dkrosner/ and /index.html 2018: 0 CDX rows (her danielarosner.com 2018 captures are a frameset pointing there).
- UW General Catalog 2018-26 editions: course lists only (round 1).
- danielarosner.com/cv and /about: 404. davidribes.com is a Squarespace page with the CV above.

### Owner questions
1. Thomas: the earlier decision about the Warfield fellowship span is now moot for 2018 (dated 2018 homepage gives the rank). None needed.
2. Garbini 2019-2023 (closed in round 1 on an endowed chair with a blank rank field) stays an owner decision from round 1.

Coordinator review: new evidence re-checked against stored captures (Rosner's two-column CV quote re-split with [...]). D-0191 marks (rounds 3): Zachry 2018, Garbini 2018, Storti 2018/2019/2020/2023. Garbini 2019-2023 (endowed chair, 2023 row prints Professor) accepted.

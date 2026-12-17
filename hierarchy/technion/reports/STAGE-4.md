# Technion stage 4: appointment periods (2026-12-11)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep technion` (task TECHNION-S4-1210, coordinator claude-s4-1210).
This run used the tools as they stood before D-0146 (2026-12-11), so the gaps step still wrote D-0080 department-year interpolations.
Gate 4 on main's current code reads those as UNRESOLVED.

- extract: 5 statements were found, and 3 were kept in `faculty-periods.json`. Yitzhak Birk ("on the faculty of the Electrical
  Engineering Department at the Technion since October 1991"), Shie Mannor (2008), Yuval Filmus (joined Technion CS in 2015).
  Two were removed by hand:
  - Isaac Keslassy 2025: the page names a 2025–2027 sabbatical at UC Berkeley, not an appointment start.
  - Igal Sason 2021: a secondary appointment in the Faculty of Mathematics, not the start of his ECE appointment.
- gaps: the ECE people page (webee/ece.technion.ac.il/people/) has no Wayback capture dated 2018, 2019 or 2020
  (`department-gap-years.json` records the CDX queries). 17 of 30 PIs got a `periods` entry in `census-overrides-school.json`.
  Each one bridges 2018–2020 with `interpolated_department_gap` evidence next to dated listings (2016 and 2026) and, for some, a 2021
  homepage capture. Under D-0146 those 2018–2020 years are still gaps.
- deep (second look over the PIs' homepages and profile-URL variants): 12 PIs got `unproven_years` and `why_unproven`
  (2018–2021, or 2019–2021 for Tomer Michaeli). No CDX lookup failed, so no redeep round ran.
  The deep step skipped the interpolated PIs (pre-D-0146 `fetch_needed`), so their years have not had a per-PI search yet.

**Gate 4: FAIL, 28 UNRESOLVED** (3 period, 128 contiguous listings). 16 are department-year gaps 2018–2020 (D-0146) and 12 are
searched gaps 2018–2021. All 28 are ECE faculty and share one hole: no archived ECE faculty list from 2018–2020 (2021 for some).
Gate 3 still passes. Next: the source ladder (task TECHNION-S4L-1210). Start with other copies and URL eras of the ECE faculty list
and dated Technion catalogs for those years.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/department-gap-years.json`
(new, CDX search log), `reviewed/census-overrides-school.json` (17 `periods`, 12 `unproven_years`).

**Not done here:** no census or build was re-run.

## Source ladder (D-0143, 2026-12-11)

Task TECHNION-S4L-1210. **Gate 4: 28 UNRESOLVED before, 19 after** (12 period, 128 contiguous listings; no new kind of error).
Gate run with main's D-0149 gate on this worktree's files.

**Department-year hole (all 28 PIs share it).** Step 1 (other copies of the ECE list): CDX for `webee.technion.ac.il/People`
(case variants, trailing slash), `/en/people/`, `/he/people/`, the host root and `www.ee.technion.ac.il/people/`. The old list has
captures only to 2017-10 (6 captures in 2017); `/en/`, `/he/` and `www.ee` have none; the root has 7, all 2017. The new site's list
(`ece.technion.ac.il/people/`, 2021-09-22) is the first dated roster after 2017 and is paginated (A to C only). Step 2: the CS
faculty directory (2018-05, 2021-01) lists CS faculty only, none of the open PIs. Steps 3 and 4: no Technion catalog, Viterbi
annual report, graduate-school supervisor list or archived JSON endpoint was found through the kit for 2018-2021. The 4-minute
cost of each shared-slot CDX query bounded the search; no source outside the kit was used.

**What closed it: own pages (D-0148, "own pages count").** The PIs' own pages on Technion hosts or personal homepages, captured in
the gap year and naming a professor title with the Electrical Engineering department. The 29 interpolated and searched PIs'
per-person captures were read from the store (stored captures 2018-2021, plus 31 fetched this run: homepage CDX, one capture per
year 2018-2020, for 17 URLs). Each cited sha256 is read from `schools/technion/raw/school-captures.sqlite`.

Closed in full (all gap years; D-0146 evidence appended to the existing period, or a reviewed ladder period):
- Neri Merhav, Idit Keidar, Ittay Eyal, Ron Meir (2018-2021, ladder period `override_period_ladder_technion_*`, start 2016):
  own pages `webee.technion.ac.il/people/merhav/`, `/~idish/`, `/people/ittay/` ("Senior Lecturer (Assistant Prof.), EE"),
  `ronmeir.net.technion.ac.il`.
- Nahum Shimkin (people/shimkin 2018, 2019, 2020), Isaac Keslassy (`~isaac/`), Igal Sason (`people/sason/`),
  Shahar Kvatinsky (kvatinsky.com), Ayellet Tal (`~ayellet/`): 2018-2020 evidence appended to the interpolated period.

Closed in part (D-0149 `gap_year_evidence`, years still open): Schechner 2018-19, 2021; Orda 2018-19, 2021; Michaeli 2018-19, 2021;
Steinberg 2018; Zelnik-Manor 2018; Atar 2019-20; Cassuto 2019; Levron 2018; Talmon 2019-20; Cohen 2019-20; Silberstein 2020;
Moses 2019-20.

**Still UNRESOLVED (19), with the one-line search summary in each PI's `gap_ladder`:**
- Orda, Schechner 2020: the PI page has no Wayback capture in 2020 (CDX lists 2019-11 then 2021-01).
- Michaeli 2020: the six 2020 captures of tomer.net.technion.ac.il hold no readable text (script-built page).
- Steinberg 2019-2021, Zelnik-Manor 2019-2021, Levin 2018-2021, Ido Tal 2018-2021: own pages captured every year name the EE
  department but no rank; these prove no year.
- Gilboa 2018-2021: his own page (2020-11, 2021) names "Associate Professor" without a department; no 2018-2019 capture.
- Atar, Cohen, Moses, Talmon 2018; Cassuto 2018 and 2020; Levron 2019-2020; Silberstein 2018-2019: the homepage's first
  Wayback capture is after the gap year.
- Crammer, Bobrowski, Soudry 2018-2020: no capture of the homepage in 2018-2020. Tamar 2018-2020: `avivt.github.io` says
  "assistant professor at Technion" without naming the department; no 2018 capture.

**Not reachable / owner decisions.** (1) The 2021 ECE roster shows the new site; a catalog or Viterbi annual report PDF for
2018-2020 would close most of the rest, but none was found. (2) Whether a Technion own page naming only "Technion" (Tamar,
Gilboa) is enough department evidence; not counted here. (3) The Hebrew faculty book (ydi'on) was not searched for lack of a known URL.
Rules: no rule was broken; fetches went only through the kit. Two earlier fetch scripts in the shared scratchpad were wiped by a
host restart; captures were already stored and are reproduced from the store.

## Source ladder round 2 (D-0143, D-0149, D-0151, 2026-12-11)

Task TECHNION-S4L2-1211, built on round 1 (branch agent/technion-s4l, not yet on main). The round-1 claim holder had finished, so the claim was
taken normally. **Gate 4 (worktree files): 19 open before, 15 after** (counts: period 16, gap_unresolved 11, contiguous listings 128; no new kind of
error). The open list is below.

**New source that worked: dated Technion news items.** The ECE people page has no capture 2018-2020, but two stored live feeds are dated:
- Technion English blog, `www.technion.ac.il/wp-json/wp/v2/posts?lang=en` (robots: allow all). Posts keep their original dates (2018-2021).
  Searched by full name, by surname, and by sweeps for "Viterbi", "Electrical Engineering", "Professor", "Technion" (15 to 147 posts a year).
- ECE news feed, `ece.technion.ac.il/wp-json/wp/v2/news` (robots bars only /staff-members; not used). 30 items in 2018-2020 (earliest 2019-01), 13 in 2021.
- Hebrew blog posts (same host, no lang parameter) for the Hebrew spellings of the open names.
The responses are stored in `school-captures.sqlite` (table `live`); each item cites the query URL, its sha256 and the verbatim quote, kind `news_item`.

**Closed in full (4 PIs).**
- Tomer Michaeli (2020: "Asst. Prof. Tomer Michaeli of the Viterbi Faculty of Electrical Engineering", 2020-06-23) and Yoav Schechner (2020:
  "Professor Yoav Schechner from the Viterbi Faculty of Electrical Engineering", 2020-10-11): reviewed ladder periods from 2016 with all four years' evidence.
- Rami Atar (2018: "supervised by Prof. Rami Atar", 2018-05-28) and Ronen Talmon (2018: Hebrew news item 2018-10-11, "Prof. Ronen Talmon"): evidence appended
  to the existing periods.

**Closed in part (D-0149 `gap_year_evidence`).** Gilboa 2019 (news 2019-09-10, Viterbi EE) plus 2020 and 2021 (own page, "Associate Professor", no department;
D-0151 department-less rule: ECE listed him in 2016-17 and from 2022); Tamar 2019 and 2020 (own page, "assistant professor at Technion"; ECE in 2017 and from 2022);
Silberstein 2018 (news 2018-08-15); Soudry 2020 ("Assistant Professor of Electrical Engineering", 2020-10-11); Cassuto 2020 (ECE news, "Prof. Yuval Cassuto in the Viterbi Department of Electrical Engineering");
Levron 2019 (ECE news 2019-02-05, "supervised by Prof. Yoash Levron"; a later item of 2019-10 calls him "Dr.").

**Still open (15 PIs), years left:** Moses 2018; Cassuto 2018; Cohen 2018; Crammer 2018-2020; Bobrowski 2018-2020; Levron 2020; Silberstein 2019; Soudry 2018-2019;
Tamar 2018; Gilboa 2018; Levin 2018-2021; Orda 2020; Steinberg 2019-2021; Tal 2018-2021; Zelnik-Manor 2019-2021. Each `gap_ladder` year carries the round-2 search log.

**Tried and failed (do not repeat).** `ece.technion.ac.il` has no capture before 2021-09. Its pages search for annual / report / yearbook finds no annual report or yearbook.
The ECE `media` REST route does not exist (404). The Technion main site blog has Hebrew posts whose `posts` dates before 2019 can be 1900; the English feed dates are sound.
`webee.technion.ac.il` prefix CDX for 2018-2020 (course and syllabus pages) returned 503 repeatedly and was stopped. No Technion or ECE annual-report PDF URL was found.
Hebrew searches for Levin, Tal, Steinberg, Zelnik-Manor, Crammer, Bobrowski, Cassuto, Moses, Levron, Orda found no professor-titled item in 2018-2021.

## Searched-no-source sweep (D-0191, 2026-12-17)

Gate 4 before: 15 open PIs. After (this branch): 0 open; 15 PIs carry `searched_no_source` (2 ladder rounds each; round 1 and round 2 searches are logged per year in `gap_ladder`).
Marked: Cassuto 2018; Cohen 2018; Crammer 2018-2020; Gilboa 2018; Levin 2018-2021; Levron 2020; Moses 2018; Orda 2020; Silberstein 2019; Steinberg 2019-2021; Tal 2018-2021; Zelnik-Manor 2019-2021; Bobrowski 2018-2020; Soudry 2018-2019; Tamar 2018.
No extra round was run: every PI-year was searched by both rounds (ECE list CDX variants, own-page captures, Technion and ECE news feeds in Hebrew and English). Not searched by either round (recorded for the owner): the Hebrew faculty book and any Technion catalog or Viterbi annual report PDF, for which no URL was found. Papers of these PI-years are not admitted (D-0191).

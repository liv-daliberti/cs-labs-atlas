# UC Irvine Stage 4 closure — 2026-12-13

**Current result: PASS.** The last unresolved PI, Mizuko Ito, has directly evidenced appointments in every interior gap year, 2021–2025. Gate 4 now counts 238 PIs covered by same-year listings and three with reviewed periods, with zero open items.

The original all-campus faculty catalogue captures already stored in `school-captures.sqlite` list **Mizuko “Mimi” Ito** in the endowed-chair section with her **Professor in Residence of Anthropology; Education; Informatics** title. Earlier passes missed the embedded nickname. Each accepted source binds its exact archive URL, SHA-256, literal quote, capture date, and one calendar year. Captures reviewed: 2021-04-12, 2022-03-02, 2023-04-11, 2024-05-20, and 2025-04-02. Identical bytes reused across years retain distinct exact capture URLs.

The school override now keeps these as both `gap_year_evidence` for the gate and `year_proofs` for the native paper builder. The earlier unresolved search log remains under `superseded_gap_review_20261213`; the prior 2023/2024 magazine evidence is retained. No career span is inferred from separated observations, no appointment starts before a listing proves it, and no departure is claimed. `faculty-periods.json` remains empty because these are individual year observations, not career-span statements.

Native build, live gates, per-lab inventory, original-source checks, and paper conservation: `reports/schools/nus-uci-stage34-20261213/`.

## Historical runs (superseded where corrected above)

# UC Irvine stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 4 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep uci` (task UCI-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`). The pages the open PIs needed were already stored.
- extract: no PI's stored pages state an appointment year at UCI, so `faculty-periods.json` is an empty list. The 262 holds are
  PIs without such a statement. All of them are settled by contiguous listings or by a period, so none needs action.
- gaps: dated Wayback captures closed some listing-gap years: Zhongping Chen 2021–2025, Gultekin Gulsen 2020–2022 and Sabee Molloi 2020
  (`gap-year-evidence.json`).
- deep (second look over 16–24 URLs per PI: homepages, profile-URL variants across URL eras, person-supplied URLs):
  - Zhongping Chen (2019–2025) and Gultekin Gulsen (2019–2022): every gap year proven by a dated capture naming them as Professor.
    Each got a reviewed `periods` entry in `census-overrides-school.json` (start 2016, the first listing; no end claimed).
  - Mizuko Ito (2021–2025) and Sabee Molloi (2017, 2019, 2020): no dated capture names them with a ladder title in those years.
    Both got reviewed `unproven_years` and `why_unproven`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers
    at build time.
  - Wayback answered 503 often during this run. Every back-off recovered before its PI's result line, so no deep look was cut short.

**Gate 4: PASS** (237 contiguous listings, 2 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new, empty: no appointment statements), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (Chen and Gulsen `periods`; Ito and Molloi `unproven_years`).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/uci/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

## Source ladder (D-0143, 2026-12-10)

Task UCI-S4L-1210. Gate 4 before: 2 UNRESOLVED (Ito, Molloi). After: 1 UNRESOLVED (Ito).

**Sabee Y. Molloi (EECS home; Radiological Sciences and Biomedical Engineering also) 2017, 2019, 2020: closed.**
- The EECS catalogue page prints only a person's primary department in 2017-2020, so it omits him; the all-campus `/faculty/` list starts 2020-07.
- Step 2, other department page: the Biomedical Engineering catalogue page (catalogue.uci.edu, robots-allowed) prints "Sabee Y. Molloi ... Professor of Radiological Sciences; Biomedical Engineering" in the 2017-05-09 and 2019-10-05 captures (sha256 e9ddfb80..., 02d7fab8...).
- 2020: the 2020-07-14 capture of `/faculty/` already in `gap-year-evidence.json` (sha256 d9bfe962...) holds.
- A reviewed `periods` entry (start 2016, no end) cites all three. The Radiological Sciences catalogue page has no captures 2017-2020 in the Wayback CDX.

**Mizuko Ito (Informatics; Professor in Residence series as in her listed years) 2021-2025: still UNRESOLVED.**
- Step 1: no stored catalogue capture of the ICS page (2020-11 to 2026-07) or of `/faculty/` (2020-07 to 2026-04) names her; she reappears in the 2026-10-06 `/faculty/` capture. Her listings end with the 2020-06 ICS page.
- Step 2: School of Education catalogue captures of 2021-04-12, 2021-08-15 and 2021-11-27 do not name her (2022-2025 Education captures exist but were not fetched: the three fetched show the page no longer carries her, and Wayback fetches ran about 2-3 minutes each).
- Step 3: archived catalogue editions sit under `/previouseditions/`, which catalogue.uci.edu robots disallows; the ICS hosts name ClaudeBot (use = none).
- Step 4: no browser-built list. Her `gap_ladder` records this.

**Gate 4 now:** 237 contiguous, 3 reviewed periods, 1 gap_unresolved.

## Source ladder round 2 (D-0143/D-0148, 2026-12-11)

Task UCI-S4L2-1211. Gate 4 before: 1 UNRESOLVED (Ito). After: 1 UNRESOLVED (Ito). Nothing closed.

**Mizuko Ito (Informatics, Professor in Residence) 2021-2025: still UNRESOLVED.**
- Connected Learning Lab (connectedlearning.uci.edu, robots allow): Wayback `/cll-team/` 2022-07-04 (sha256 64a5e09a...), `/faculty/` 2022-07-03 (f5f3c57b...), `/people/` 2021-04-16 (ff429960...) and 2021-10-27 (b961df09...). They list her as "Mimi Ito Director" / "Director, Connected Learning Lab" and under "Faculty Governance Team"; none prints a professor title or her department, so they prove no professorship. CDX lists 26 `/cll-team/` captures 2022-2025 and 11 `/faculty/` captures 2022-2025; the other captures were not fetched because the fetched ones show the same lab-director wording and the 2022-07 team page is the earliest.
- Anthropology (joint appointment): `www.anthropology.uci.edu/people/` captures 2021-06-12 (6672f2ba...), 2023-07-26 (17a93552...) and 2024-10-05 (a889e985...) do not name her; the 2025-01-14 capture was queued but not read before this report. The 2021-2022 school-of-Education and Anthropology person URLs `education.uci.edu/person/mizuko-ito` and `anthropology.uci.edu/people/mizuko-ito/` have no CDX captures.
- UCI Faculty Profile System: no CDX captures of `faculty.uci.edu/profile/?facultyId=6508` (four URL variants) in 2021-2025. The stored live capture (fetched 2026-12-06, sha256 10b22bb2...) reads "Mizuko Ito Professor in Residence ... Department of Informatics": current, not dated in a gap year.
- Catalogue Informatics/ICS page: no new captures (already exhausted in round 1; `/previouseditions/` is barred).
- Own homepage itofisher.com: robots bar this project (ours and AI groups both false), not used. UCI News: no URL with evidence of naming her professor in 2021-2025; not queried.
- Left or retired? No. The 2026-12-06 profile shows her still Professor in Residence, so D-0148 does not apply and her period is not ended.
- Not reachable: itofisher.com (robots); Wayback CDX answered in 4-5 minutes per query this run.

## Source ladder, leftovers round (D-0143/D-0149, 2026-12-11, task UCI-S4L3-1211)
Gate 4 before: Mizuko Ito, 5 gap years (2021-2025). After: still UNRESOLVED, 3 gap years (2021, 2022, 2025). No gap was accepted.
- **Closed per year (D-0149 `gap_year_evidence`):** 2023 by UC Irvine Magazine Spring 2023 issue ("Virtual Solace": "informatics professor-in-residence"); 2024 by the Spring 2024 issue ("Generating the Future with AI": "Ito is professor-in-residence of informatics"). Both on news.uci.edu, fetched live through the kit on 2026-12-11; host added to the charter (`live`, robots allows `*`, Crawl-delay 30).
- **Still open:** 2021, 2022, 2025. Tried this round: news.uci.edu 2025 articles (2025-03-26, 2025-08-04) and socialecology.uci.edu (event July 2025, news item): none prints a professor title for her; the 2022 "UCI in the News" item the search index cites answers 404; the Informatics site (ics.uci.edu / informatics.uci.edu) is barred by robots (host use = none). No retirement or departure: faculty.uci.edu still shows "Professor in Residence".
- Owner decision candidate: a dated "Professor in Residence since X" statement would close all three under D-0148; none was found on a permitted host.

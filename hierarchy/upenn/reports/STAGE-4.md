# Penn stage 4: appointment periods (2026-12-10)

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 6 open items:
PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep upenn` (task UPENN-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`).
- extract: the tool found 3 statements. Hand review kept 1 of them (`faculty-periods.json`): Yuting Wei 2021, from her Wharton
  profile ("Assistant Professor ... University of Pennsylvania, 2021-present"). Two were removed:
  - Ali Jadbabaie 2008: the quote is about his former postdoc Victor Preciado ("2008-2012, currently an assistant professor of
    Electrical and Systems Engineering at University of Pennsylvania"), not about Jadbabaie. The period also claimed no end, so it would
    have bridged him past his move from Penn. His listings (2016–2017) are contiguous.
  - Danaé Metaxa 2026: the year came from a dated news item ("06/2026 - I am recruiting another postdoc"), not from an appointment
    statement. Their listings (2023–2026) are contiguous.

  No `faculty_end_moved` evidence. The 183 holds are PIs without an appointment statement on a stored page. All of them are settled by
  contiguous listings or by a period, so none needs action.
- gaps: Jan Van der Spiegel's 2021 was closed by a dated capture (`gap-year-evidence.json`); no other gap year was.
- deep (second look over 8–33 URLs per PI: homepages, profile-URL variants across URL eras, person-supplied URLs): no dated capture
  names these PIs with a ladder title in their gap years. Each got reviewed `unproven_years` and `why_unproven` in
  `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - Li-San Wang (2020, 2021) and Jan Van der Spiegel (2020, 2021).
  - Linda Zhao, Michelle J. Johnson, Edgar Dobriban and Bhaswar B. Bhattacharya (2018 each). Three of the four are Wharton Statistics,
    so the shared 2018 gap is most likely a missing 2018 department-list capture, not four real absences.
  - No CDX lookup failed in the deep step, so no deep look was cut short.

**Gate 4: PASS.** The run's gate counts were 147 contiguous listings, 3 with a reviewed period, 6 gap_reviewed_unproven and 0 open.
After the two removals Jadbabaie and Metaxa count as contiguous listings instead: 149, 1, 6, 0 open. Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new),
`reviewed/census-overrides-school.json` (six `unproven_years` entries).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/upenn/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.

## Source ladder (D-0143, 2026-12-10)

Task UPENN-S4L-1210. Gate 4 before: 6 UNRESOLVED PIs (gap_unresolved). After: 4 (149 contiguous listings, 3 reviewed periods (1 before, 2 new), 4 `gap_unresolved`). Every page below was fetched through the project kit; sha256 values are in the
reviewed periods or in `schools/upenn/raw/school-captures.sqlite`.

**ESE 2020-2021 (Jan Van der Spiegel): CLOSED.** The 2021 capture was already in `gap-year-evidence.json`.
- Step 2 (department page, same year): the old SEAS directory (`www.seas.upenn.edu/directory/departments.php?departments=...ESE`) captured
  2020-06-04 prints "Jan Van der Spiegel Professor Electrical and Systems Engineering (ESE)" (sha f6235b75...). Closes 2020.
- Caveat: `directory.seas.upenn.edu/electrical-and-systems-engineering/` captured 2020-11-08 and 2020-12-13 lists him under Professor Emeritus.
  Not used as proof; the 2021-06-04 capture of the same page prints Professor again. Owner may want to look at this.

**PM&R / GRASP 2018 (Michelle J. Johnson): CLOSED.**
- Step 2: GRASP `/people` has 0 captures in 2018 (three URL forms). Her Rehabilitation Robotics Lab home page (`www.med.upenn.edu/rehabilitation-robotics-lab/`, 8
  captures in 2018) names her only as director; its About Us page captured 2018-03-15 prints "Michelle J. Johnson, PhD, is an Assistant Professor
  of Physical Medicine and Rehabilitation at the University of Pennsylvania" (sha 7bd2ce9e...). Closes 2018.

**Wharton Statistics 2018 (Linda Zhao, Edgar Dobriban, Bhaswar B. Bhattacharya): UNRESOLVED.**
- Step 1: `statistics.wharton.upenn.edu/faculty/faculty-list/` has 0 captures in 2018 (any status; with and without slash). The `/faculty/` prefix,
  `faculty-awards`, `department-information/faculty-gallery`, `postdocs-scholars`, `find-an-expert`, `research/research-listing`, `/profile/dobriban`
  and `www.wharton.upenn.edu/faculty/{zhao,dobriban,bhattacharya}.cfm` also have 0 captures in 2018. The roster has captures 2016-06, 2017-10 and 2019-01 only.
- Step 2: the Wharton faculty directory (`www.wharton.upenn.edu/faculty-directory/`, 10 captures in 2018; the 2018-03-26 and 2018-04-02 ones read) lists
  all three by name with no title, so it is corroboration, not proof. The statistics home page 2018-06-11 features Dobriban ("Featured Faculty") with no title.
  Zhao's old home page 2018-12-02 is a one-line welcome.
- Step 3: `catalog.upenn.edu` answers the kit with a 202 (challenge); not worked around. No dated Wharton or Penn catalog edition was reachable.
- Step 4: no archived JSON found.

**Pathology / CIS 2020-2021 (Li-San Wang): UNRESOLVED.**
- Step 1: the CIS directories (old php directory 2020, 5 captures; `directory.seas` 2020-11 to 2021-10, 9 captures; first four read per URL) do not list him
  (he appears there as a CIS secondary from 2022).
- Step 2: his lab home page (2021-12-07) has no title; `lisanwanglab.org/lswang/vitae/` has 0 captures in 2020-21; `penn-ngc.org` has captures from 2021-09 only (listed, not read).
- Step 3: as above, no catalog reachable. Step 4: none.

**Not reachable:** `catalog.upenn.edu` (202 challenge, robots unreadable). Penn Medicine faculty pages (`www.med.upenn.edu/apps/faculty/...`) were not queried: no
URL for Wang or the Wharton PIs is known from evidence.

## Source ladder round 2 (D-0143/D-0148, 2026-12-11)

Task UPENN-S4L2-1211. Gate 4 before: 4 UNRESOLVED (Wharton Statistics 2018 x3, Li-San Wang 2020-2021). After: 1 (Edgar Dobriban 2018); 6 reviewed periods.
All pages were fetched through the project kit (Wayback via `school_web`/`wb`, Penn Almanac live under its robots, Crawl-delay 10); every sha256 cited is in `schools/upenn/raw/school-captures.sqlite`.

**Wharton Statistics 2018: Linda Zhao and Bhaswar B. Bhattacharya CLOSED, Edgar Dobriban still UNRESOLVED.**
- New step-2 source: the department's old per-person host `www-stat.wharton.upenn.edu` (CDX prefix, 2018: 1011 rows). Round 1 had only tried `statistics.wharton.upenn.edu` pages.
  - Zhao: `~lzhao/me/` captured 2018-01-14 (sha 3ccb18e1...): "Department of Statistics The Wharton School University of Pennsylvania ... I am a professor of statistics at the University of Pennsylvania." Closes 2018 (own page, D-0148).
  - Bhattacharya: `~bhaswar/` captured 2018-05-03 (sha 8a0b828f...): "Assistant Professor Wharton Statistics Department University of Pennsylvania". Closes 2018.
- Dobriban has no page on that host and none on `statistics.wharton.upenn.edu` in 2018: CDX prefix of the host in 2018 (346 rows) holds the home page (2018-01-07, 2018-06-11), six other people's profiles, and no `/profile/dobriban/` or `/profile/33028/`; `dobriban.github.io` 0 captures in 2018; `www.wharton.upenn.edu/faculty/{dobriban,zhao,bhattacharya}.cfm` 0 (200) captures.
  The home pages feature him ("Featured Faculty") without a title.
- Penn Almanac (almanac.upenn.edu), vol 64 no 16-36 and vol 65 no 1-18 (Jan-Dec 2018, 39 issues, read in full): no promotion, honors or appointment item names Dobriban, Zhao or Bhattacharya with a title. The only hit is Linda Zhao as widow in the Lawrence Brown death notice (no title). Nothing used.
- Statistics `wp-json` root was captured 2018-01-07; no `wp/v2` endpoint was. Wharton faculty directory 2018 captures (4 stored: 03-26, 04-02, 05-07, 06-04) are name lists only.

**Pathology / CIS 2020-2021 (Li-San Wang): CLOSED.**
- 2020: the Pathology department site `pathology.med.upenn.edu/department/people/511/li-san-wang` captured 2020-01-10 (sha 4197bd16...): "Associate Professor of Pathology and Laboratory Medicine, Associate Professor of Genetics, Co-Director, Penn Neurodegeneration Genomics Center". Found through the CDX prefix of the pathology host (1815 rows in 2020-21); round 1 had not queried that host.
- 2021: the PNGC faculty page `www.penn-ngc.org/faculty/` captured 2021-09-20 (sha 2ddb110c...): "Co-Director ... Professor, Pathology & Laboratory Medicine". Almanac vol 67 no 26 (2021-02-09) also prints "Li-San Wang, professor of pathology and laboratory medicine" (corroboration, not cited).
- His own lab/personal pages (2020-03 `~lswang/`, 2020-11 wp-json page) carry no title.

**Jan Van der Spiegel (emeritus wobble): unchanged.** The 2020-11/12 `directory.seas` captures list him under Professor Emeritus, but the 2021-06 capture prints Professor again; a later contradicting listing means no D-0148 retirement date exists. Closed status stays.

**Not reachable:** `catalog.upenn.edu` (challenge, not worked around).

Gate 4 after: 149 contiguous listings, 6 periods, 1 `gap_unresolved` (Edgar Dobriban 2018).

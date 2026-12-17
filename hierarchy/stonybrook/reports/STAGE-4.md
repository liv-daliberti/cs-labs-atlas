# Stony Brook stage 4: appointment periods (2026-12-10)

**Current gate 4: FAIL, 2 UNRESOLVED PIs.** The PASS below records the earlier policy and is superseded by D-0143.

Owner request 2026-12-10 (D-0142): every school that passed stage 3 goes through stage 4. Before this run, gate 4 had 2 open items:
two PIs whose professor-rank span had listing gaps and no reviewed period.

**Run.** `tools/periods_school.py fetch | extract | gaps | extend | truncated | deep stonybrook` (task STONYBROOK-S4-1210, coordinator claude-s4-1210).
- fetch: only the PIs stage 4 still needs (`fetch_needed`); neither open PI has a listed homepage, so nothing was fetched.
- extract: 6 periods from the PIs' own appointment statements (`faculty-periods.json`: Stanley Bak 2020, Xiaojun Bi 2017, Hong Qin 1997,
  R. Sekar 2006, Susan Brennan 1990, Shan Lin 2014). No closing statements, so no `faculty_end_moved` evidence. Hong Qin's 1997 start was
  checked by hand: his biography says he was an Assistant Professor at Stony Brook from September 1997. The 133 holds are PIs without an
  appointment statement on a stored page. All of them are settled by contiguous listings or by a period, so none needs action.
- gaps / deep: George Teodoro (gap years 2017, 2018, 2023) and Rajarsi Gupta (2023) were searched on 16 URLs each: homepages, BMI profile-URL
  variants across URL eras, and unit listings. No dated capture names them with a ladder title in those years. Both got reviewed `unproven_years`
  and `why_unproven` in `census-overrides-school.json`. Those years prove nothing (R-PAP-01), and R-PAP-28 bridges their papers at build time.
  - The first deep pass hit Wayback 503s on 4 CDX lookups, so Gupta's deep look was re-run when Wayback answered again. Same result: 2023 unproven.

**Gate 4: PASS** (83 contiguous listings, 41 with a reviewed period, 2 gap_reviewed_unproven, 0 open). Gate 3 still passes.

**Files:** `reviewed/faculty-periods.json` (new), `reviewed/gap-year-evidence.json` (new), `reviewed/census-overrides-school.json` (two `unproven_years` entries).
The derived `deep-gap-evidence.json` and `holds.json` stay untracked in schools/stonybrook/derived.

**Not done here:** no census or build was re-run. Stage-7 paper windows pick up the new periods at the school's next rebuild.


## Source ladder (D-0143, 2026-12-10)

Initial source checks are complete; additional archive lookups remain in progress under
STONYBROOK-S4L-1210. This is a partial search record, not a completed ladder or accepted gap.
Gate 4 remains FAIL: 2 UNRESOLVED PIs, 4 PI-years; 83 contiguous listings and 41 reviewed periods.

| Department | Year | Unresolved PIs |
| --- | --- | --- |
| Biomedical Informatics | 2017 | George Teodoro |
| Biomedical Informatics | 2018 | George Teodoro |
| Biomedical Informatics | 2023 | Rajarsi Gupta; George Teodoro |

1. Same-page copies: the kit's successful original-roster CDX response for 2017–2023 contains eight
   captures, all in 2019–2022. No capture in any target year. The trailing-slash copy remains pending.
2. Other department pages: saved 2019/2022/2024 roster menus link `/people/faculty`; the department
   homepage is another source-backed target. Dated copies remain pending.
3. Dated publications: discovered the official graduate bulletins for
   [Spring 2017](https://www.stonybrook.edu/bulletin-archives/_media/gradbulletin-spring2017.pdf),
   [Spring 2018](https://www.stonybrook.edu/bulletin-archives/_media/gradbulletin-spring2018.pdf), and
   [Fall 2023](https://www.stonybrook.edu/bulletin-archives/_media/fall2023gradbulletin.pdf).
   The kit refuses new requests to www.stonybrook.edu because of its stored 2026-12-07 access refusal
   at `/commcms/chemistry/people/`. These are unread leads; they prove no appointment. No alternate
   transport, hostname or archive route was used to evade that block.
4. Data behind pages: faculty names are present in the saved raw roster HTML. Drupal settings identify
   `node/106` and `node/562` as copies of the two rosters. Their dated copies remain pending; no separate
   faculty-data endpoint has been identified.
5. Missed profile eras: the previous deep run tried hyphenated names. The reviewed stage-3 sources
   already contain the actual `/people/rajarsi_gupta` and `/people/george_teodoro` URLs. These exact
   URLs, plus their source-discovered `node/976` and `node/986` copies, are queued for dated lookups.

### Teodoro: source qualification requires review

The full [2016 BMI roster](https://web.archive.org/web/20160410202404id_/https://bmi.stonybrookmedicine.edu/people)
reads “Assistant Professor, Department of Computer Science-UnB University of Brazil”. Its stored original
SHA-256 is `8ce8f10b7da81ea2847f2f362b88039ebd60f04081fb5fa1c67100a04ba2993d`; the bytes and full quote
were checked. The same foreign affiliation remains in the stored 2019, 2020, 2021, 2022 and 2024 copies.
The census-additions quote stops before the department and institution. His saved current
[official profile](https://bmi.stonybrookmedicine.edu/people/george_teodoro) names a UFMG professorship
and describes his Stony Brook role as an affiliated collaborator; original SHA-256
`239e61d77f74300a5981a767c26cdf16914bfbbb248622ff8297fe1fb240dcb6`.

This raises an admission/source-qualification issue, recorded for review in
STONYBROOK-TEODORO-SOURCE-REVIEW-1210. Neither a Stony Brook appointment nor a departure is inferred.
His existing admission and all unresolved years are preserved pending that review.

The restartable search job, raw receipts and source-context checks live in
`scratch/s4-1210/stonybrook-ladder/`. Search completion still requires evidence review before any
reviewed period can be written. No PI-year has been closed by this preflight. Nothing has been landed.


## Source ladder round 2 (D-0143, D-0189, D-0191, 2026-12-17)

Gate 4 before: 3 open (Steven Skiena no period; Rajarsi Gupta gap 2023; George Teodoro gaps 2017, 2018, 2023).
After (with the D-0191 gate code of branch agent/s4-sns-1217, not yet on main): 0 open; 43 reviewed periods, 1 searched_no_source PI.
Without that code the gate shows 1 open (Teodoro).

- **Rajarsi Gupta, 2023: closed.** The BMI `/people/faculty` page, Wayback capture 2023-08-05 (sha256 b2fe5025...fd27, stored in
  schools/stonybrook/raw/school-captures.sqlite), names him "Assistant Professor, Department of Biomedical Informatics". The
  `/people` roster has no 2023 capture; the round-1 index query had not covered `/people/faculty`. Reviewed period 2020 to open.
- **Steven Skiena, no period: D-0189 rung 2 (lower bound 2016).** His own page and the stored captures give no appointment year.
  The earliest dated official source stored is the Fall 2016 Graduate Bulletin ("Skiena, Steven3, Professor"; footnote 3 =
  Department of Computer Science). Earlier editions: CDX queries for gradbulletin 2014-2016 returned repeated 503 and were not read;
  retry later could move the start earlier. Papers before 2016 are not admitted (fail closed).
- **George Teodoro, 2017/2018/2023: searched_no_source (D-0191, 2 rounds).** The preflight conflict is confirmed: the BMI roster
  captures (2016 to 2024) and the 2023-08-05 faculty page all print "Assistant Professor, Department of Computer Science, UnB
  University of Brazil", and his own profile calls him an Affiliated Collaborator. No BMI roster capture exists for 2017 or 2018;
  BMI homepages of 2017-06-20 and 2018-09-01 list no faculty; none of the ten stored graduate bulletins names him. No year is
  proven; his papers of those years are not admitted. His admission as a Stony Brook PI is itself questionable (owner review).
- Round-1 branch agent/stonybrook-s4l (Codex preflight) was cherry-picked; its Teodoro `appointment_source_review` is kept as is.
- Not completed: a CDX lookup for www.stonybrookmedicine.edu/bmi (2017-2018) hit repeated 503/504 and is not logged as searched.

# The University of Hong Kong (hku) stage 1 - 2026-12-10 (claude-hku-s1-1210, task HKU-S1-1210)

Gate: `stage-gate hku 0 1` pass (0 open, roster_years_open 0).

## Departments and slots
CS (Department of Computer Science, School of Computing and Data Science since 2024-07-01): one slot, "CS academic staff". AIDS (Department of AI and Data Science, formed 2025, same school; added 2026-12-10 on the coordinator's acceptance of owner question 1): one slot, "AIDS academic staff". Affiliated units (EEE, SCDS, DASE, SAAS, IDS) have no slots.

## URL eras (exact-URL CDX, www.cs.hku.hk throughout)
| era | URL | captures | format |
|---|---|---|---|
| 20160101-20190930 | /people/academic.jsp (found from the 2016 homepage People menu) | 38, 20160317..20190906 | hku_cs_any |
| 20191001-20261231 | /people/academic-staff/ (Joomla) | 51, 20191017..20261002 | hku_cs_any |
Stage 0's idea that the department moved host is not borne out: CS stayed on www.cs.hku.hk (cs.hku.hk from 2024 is the same site); www.cds.hku.hk only has a school-wide guide.

## Formats (tools/listing_formats.py) and fixtures (tests/test_hku_listing_formats.py, from captures 20160523, 20180520, 20200513, 20240602)
`hku_cs_groups` (2016-18H1 grouped table, titles = group headings), `hku_cs_tables` (2018-2023 per-person tables, old JSP and Joomla), `hku_cs_cards` (2022-04- div.profile_view cards), `_hku_honorary` ("Name - Honorary Professor" lines, 2018H2-2023), dispatch `hku_cs_any`. No pager; office codes dropped.

## Chain
Link 1 job 32811050 completed (unplanned slot-halves 0); 32811051..32811055 were no-ops. 22 captures, all plan rows ok.

## Rows (listing_rows: 1137 rows, 190 distinct CS people over 2016-2026)
Rows per half-year: 2016 32/32, 2017 32/30, 2018 30/49, 2019 51/54, 2020 56/65, 2021 64/69, 2022 69/74, 2023 52/59, 2024 60/63, 2025 63/44, 2026 44/45.
Every capture's parsed count was cross-checked against the page (profile_view cards, profile links, honorary text lines): no unparsed entries.
Explained steps: 2018H2 jump = the "Honorary and Visiting Staff" block (about 21 lines) appears in the JSP page from 2018H2 (absent 2016-2018H1, where only 2-4 "Honorary Staff" rows exist). 2023 drop = the visiting/honorary list shrank from about 34 to 11-13 lines (page content, parser agrees with the text). 2018 and later titles for some honorary entries are only "Honorary X Professor".

## The 2025 split (important)
The 2025-10-07 capture's intro reads: the School "comprising the Department of Computer Science and Department of Statistics and Actuarial Science and Department of AI and Data Science" (the 2025-03 capture lists only the first two). The CS page falls from 63 to 44 entries between 2025H1 and 2025H2: about 27 people (e.g. Ma Yi, Yu Yizhou, Luo Ping, Kao, Komura, Xu Dong, Gao Shenghua) leave the page; they are in the new department, whose roster is at ai.hku.hk (csai.cds.hku.hk is only a teaching site). So 2025H2-2026 CS rosters are narrower than before, by a reorganisation and not a parse loss. Also, from 2025 the page cross-lists EEE staff marked "(EEE)" and name strings carry Chinese names.

## AIDS (Department of AI and Data Science), added 2026-12-10
- Host ai.hku.hk (Joomla, the same profile_view cards as the CS site). NOT csai.cds.hku.hk, which is a teaching site (study plans, regulations) with no roster and no robots.txt (404). Robots of ai.hku.hk (read 2026-12-10): `User-agent: *` disallows Joomla system folders and one person's profile path only; no AI-crawler group, so D-0141 does not bar it. Charter host row added (use live); `school_hosts.py hku`: 10 hosts, 0 inconsistent.
- Era: ai.hku.hk/people/academic-staff/ from 20250701 (exact-URL CDX: 6 captures 20251205..20260718; the /index.php/people/academic-staff form has 4, 20250907..20261202; first archived roster capture 2025-09-07). Format hku_cs_any (cards; fixture AIDS_2025 cut from the 20251205 capture, no contact lines).
- Chain: link 32811762 (afterany, appended to hku-chain.txt) COMPLETED; plan_fetch --check: 0 unplanned slot-halves. Rows: AIDS 2025H2 50, 2026H1 55, 2026H2 57 (61 distinct people). CS 2025H2 44, 2026H1 44, 2026H2 45.
- The 2025H2 CS drop (63 to 44) is the split: the roughly 27 people who moved appear on the AIDS roster from 2025H2 (and on the CS page up to 2025H1). Pre-2025H2 AIDS years 2016-2024 are recorded in `listing_gaps` (department not yet formed; its people are on the CS roster). Stage 2 should treat CS 2016-2025H1 plus AIDS as the computing-department population for comparability.
- Chinese name spans follow some names on the cards ("Cao, Yuan 曹原"); name_listed keeps them as listed.

## Open years
CS: none. AIDS: 2016-2024 in listing_gaps as NOT APPLICABLE pending owner review (see next section). Caveat: from 2025H2 the CS roster is not comparable to earlier years until the new department is placed (resolved: AIDS added as a department).

## Owner questions
1. (ACCEPTED, done) Department of AI and Data Science (host is ai.hku.hk, not csai.cds.hku.hk; formed 2025, took about 27 CS-page people): recommend adding it as a second department with its own slot at stage 1-2 (computing/AI core; same school as CS), with a host row in the charter after reading its robots; the 2025H1 CS page lists these people as CS, so they would be CS before and DAIDS after.
2. (ACCEPTED) "(EEE)" cross-listed staff on the CS page from 2025: recommend keeping them as listed and letting stage 2 assign home departments.

No new reviewed files.

## Gap pass 2026-12-10 (owner: close year gaps, no accepted gaps)
CS: no gaps, nothing to do. AIDS 2016-2024 are before the unit existed, so they are not applicable, not roster gaps. Founding evidence (proposal, NOT owner-reviewed; `founded_year` is deliberately NOT set in the charter because the gate rejects a founded_year without reviewed_by="owner"):
- AIDS founded 2025-07-01. Source: https://ai.hku.hk/about-us/our-history (official unit history page, read live 2026-12-10 through school_web; robots of ai.hku.hk name no AI crawler). sha256 of the stored body fd38ebd0f45bda000ce0fdd0a264811490005cd2f7cf1fa21674c3515c09717f. Quote: "On July 1, 2025, School of Computing and Data Science reformed Department of Computer Science to become two divisions, namely Division of AI and Data Science and Division of Computer Science".
- Wording caveat for the owner: the page calls the unit a Division (and "Division Head"), while the site letterhead gives 人工智能與數據科學系 (department) and the roster page says Department. The charter keeps "Department of AI and Data Science". The date is the same either way.
- 2025H1 is also before the unit (it formed 2025-07-01); the gate works by year and 2025H2 is covered, so only 2016-2024 are listed as not applicable.
- Machine-readable proposal: scratch/onboard44-s1-1210/hkugap_founding_proposal.json; checked with the gate's own `unit_founding_year` (owner fields faked in memory only): valid.
- The evidence body is stored in the overlay copy of school-captures.sqlite (scratch/onboard44-s1-1210/hkugap_tree/hku/raw); it must be present in the shared schools/hku/raw/school-captures.sqlite before the owner's founded_evidence can pass the gate (fetch again with school_web live at landing, same URL, if the sha differs).
Result: gate 1 pass; roster_years_open 9 (AIDS 2016-2024, all pre-founding) until the owner reviews the proposal; CS 0.

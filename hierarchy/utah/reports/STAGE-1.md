# University of Utah (utah), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/utah-s1` (not landed); gap pass on `agent/utah-s1gap`. Gate: `atlas stage-gate utah 0 1` **pass** (stage 0 pass; stage 1: 1 department, 2 reviewed gap years, `roster_years_open` 0).

## Departments and slots
- One department: CS = Kahlert School of Computing (www.cs.utah.edu/people/faculty/). ECE, SCI, Math, BMI and ME are affiliated units and get no stage-1 slots (they enter at stage 2).
- One slot, `CS faculty (current, Kahlert School of Computing)`, unpaged (`is_paged` false on every capture).

## URL eras and formats
- The faculty URL never changed: exact-URL CDX (collapse=timestamp:6) gave 87 captures, 20161222 to 20261202. The page changed template three times at that URL.
- `utah_cs_table` (2016-2019, `<h8>` name inside table#people rows), `utah_cs_table2` (2020-2022, rebuilt table#info; name and title in one cell in some rows), `utah_cs_cards` (2023-2026, WordPress isotope cards `div.tmb`, name h2, title h4). The slot names the dispatch `utah_cs_any`.
- Fixtures cut from real stored captures (20161222, 20200807, 20220523, 20240602) in `tests/test_utah_listing_formats.py`; contact lines are never kept.
- The table-to-cards switch falls between 20220523 and 2023-03 (2022 captures parse as tables, 2023 as cards); no capture was unusable.
- Zero truncated ("...") titles.

## Captures and rows
- Chain `utah-captures`: 32806862, 32806863, 32806864, 32806865, 32806866, 32806867, all COMPLETED. The first link logged `utah unplanned slot-halves: 0`; `plan_fetch.py utah --check` passes.
- `listing_rows.py utah`: 1,727 rows, 156 distinct printed names in CS (20 captures).
- Distinct people per year: 2016 69, 2017 72, 2018 74, 2019 79, 2020 77, 2021 80, 2022 92, 2023 110, 2024 113, 2025 114, 2026 103.
- From 2023 the page lists adjuncts as name-only cards (34 rows per half in 2023, 37 in 2024-2025, 27 and 23 later) and one 2019H2 row has no title. Owner decision 2026-12-10: kept with empty titles, not ladder evidence. The 2022 to 2023 jump (92 to 110) is these cards plus new hires.

## Gap pass (2026-12-10, owner: no accepted gaps), branch `agent/utah-s1gap`
Open before: 2016H1, 2020H1. After: both **partial** through dated evidence (stage 1 gate: `roster_years_open` 0, `roster_years_partial` 0; `dated_evidence_halves`: 2016H1 37 names, 2020H1 39 names). Nothing is UNRESOLVED, but neither half is a complete roster.
- Step 1 (same page, other copies): prefix CDX (collapse=urlkey) of `cs.utah.edu/people` for 2016-01..06 and 2020-01..06 returned 0 captures of any status 200, in any www/http/slash form. `cs.utah.edu` captures that exist in those halves are the homepage, news posts and project pages. Only 20200113 301 (http to https redirect of /people/faculty/).
- Step 2 (other pages of that year): the 2016-01-06 homepage menu links People only to /people/faculty/, /people/staff/ and /people/administration/. Prefix CDX of `cs.utah.edu/research`: 2020-01..06 has 0 captures; 2016-01..06 has 11 (`/research/areas/` and nine area pages, 20160107-20160331: graphics, hci, ia, nlp, pafm, scientific, security, systems, viz). Those pages could add research-area membership for 2016H1 but would list the same regular faculty the handbook names; they were not fetched or parsed (Wayback answered 503/504 for most of the session and a host-wide filtered CDX query never returned). Available if the owner wants a second 2016H1 source.
- Step 3 (dated publications): the University of Utah General Catalog (catalog.utah.edu) is a Coursedog JavaScript application (no archivable list), so not used. The School of Computing Graduate Handbook is a dated, per-academic-year PDF: edition 2015-2016 covers 2015H2-2016H1, edition 2019-2020 covers 2019H2-2020H1. Both are live at `graphics.cs.utah.edu/program/gradhandbook_<YYYY-YY>.pdf` (byte-identical to the older `www-old.cs.utah.edu/docs/Graduate/` copy of 2015-16).
  The 2015-16 edition has a FACULTY section: 37 regular faculty with rank (4 research, 5 clinical, 19 adjunct faculty are counted in its introduction but not listed). The 2019-20 edition ("removes info on faculty and research areas") keeps the administration and a track-faculty list per computing track: 39 SoC names (ECE, Math, ME members and two variant spellings of listed people dropped), no ranks.
  Evidence file: `hierarchy/utah/reviewed/dated-evidence.json` (two sources, receipted by url, sha256 and fetched_at; every quote is the printed name). It needs `tools/profile_evidence.py` / `listing_rows.py` from branch `agent/profile-evidence` (not yet on main at the time of writing): rows, coverage and the gate headline above were produced with that branch's code against a scratch overlay tree and this charter. On main without it the file is ignored and 2016H1/2020H1 read as open.
- robots: `graphics.cs.utah.edu` has no robots.txt (HTML 404), `www-old.cs.utah.edu` has `User-agent: *` Disallow /cgi-bin/ and a SemrushBot group only; no group names a Claude or anthropic crawler (D-0141). Host `graphics.cs.utah.edu` added to the charter (use live, PDF handbook directory only), `school_hosts.py utah` run.
- Step 4 (JSON endpoints): none; the faculty page is server-rendered. Step 5 (profile pages) not run: tools/profile_evidence.py was not on main, and per-person pages would only add ranks to names the handbooks already give.

## Owner questions
- None open. Reviewed files added: none.

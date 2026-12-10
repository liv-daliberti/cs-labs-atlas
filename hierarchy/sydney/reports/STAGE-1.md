# University of Sydney (sydney), stage 1: sources and captures

Date: 2026-12-10. Branch `agent/sydney-s1`. Gate: `atlas stage-gate sydney 0 1` pass (stage 1: 1 department, 7 reviewed gap years, `roster_years_open` 4).

## Departments and slots
- One computing department, CS: School of Information Technologies (Faculty of Engineering and IT) until it was renamed School of Computer Science in November 2018 (the faculty site first has `about/school-of-computer-science.html` on 2018-11-18; this corrects the stage-0 note that put the merger in the 2010s). `title_match` covers both names.
- Slots (all kind main): `CS 2016 professors`, `CS 2016 associate professors`, `CS 2016 lecturers` (one listing group), `main` (five URL eras below, one group per era span), `live profiles group 2026`.

## URL eras, formats, fixtures (tests/test_sydney_listing_formats.py, cut from stored captures)
| era | URL | format |
|---|---|---|
| 2016 | sydney.edu.au/engineering/it/about/people/{professors,assocprofessors,lecturers}.shtml | `sydney_it_tables` (title lines as printed: "Dr", "Senior Lecturer in ...") |
| 2016-10 to 2017 | .../it/about/people/list.php (CMS A-Z StaffList, names only) | `sydney_it_staff_list` (no titles on the page) |
| 2018 H1 | .../about/school-of-information-technologies/school-staff.html (one capture, 2018-05-12) | `sydney_cs_school_staff` |
| 2018-11 to 2019 | .../about/school-of-computer-science/school-staff.html | same |
| 2019-12 to 2022-06 | www.sydney.edu.au/engineering/schools/school-of-computer-science/school-staff.html | same (heading is "Academics", in 2022 "Academic Staff") |
| 2022-07 to 2026 | .../school-of-computer-science/academic-staff.html | JavaScript shell, parse 0 (see gaps) |
| 2026 live | profiles.sydney.edu.au/groups/177744/experts?perPage=100 | `sydney_profiles_group` |
`sydney_cs_any` dispatches over all of them. `is_paged` is false everywhere; the live pager is client-side buttons, `perPage=100` returns the whole group server-rendered.

## Captures and rows
- Chain 32812022-32812027 (link 1 timed out at 59 min and resumed; link 2 finished: 0 unplanned slot-halves), plus 32813429 after the 2022 format fix and `replan.py sydney main`. Ids in scratch/onboard44-s1-1210/sydney-chain.txt.
- `listing_rows.py sydney`: 610 archived+live rows (72 live), 148 people in CS. Distinct people per year: 2016 70 (category pages 33, list.php 37), 2017 42, 2018 21, 2019 50, 2020 50, 2021 48, 2022 48, 2023-2025 none, 2026 72 (live).
- Live roster: Research profiles group "School of Computer Science" (72 people incl. research and teaching-only staff, positions as printed). The faculty academic-staff URL 301-redirects there; robots of profiles.sydney.edu.au disallow only `*/publications$`; no group names ClaudeBot or anthropic-ai. Host added to the charter as `live` and to hosts.json (`school_hosts.py`). The manifest `reviewed/live-listing-sources.json` is complete: 72 entries, one page. Note that `listing_rows.py` reads the manifest from the main checkout path until this branch lands, so the 72 live rows appear in main only after landing (verified here with the manifest path patched).

## Open years (charter `listing_gaps`)
- 2018H2, 2020H1: no archived 200 capture of a roster URL. 2018H1 is a partial roster (professors and associate professors only, 21 people, no lecturers).
- 2022H2 to 2026H1: the archived academic-staff page is an empty JavaScript widget. The endpoint was read from the archived faculty bundle (frontend-js, 2024-06-05): `/AcademicProfiles/interfaces/rest/getMembersByCodeAndJobType/5000053030H0000H2800/1` on www.sydney.edu.au (also api.profiles.sydney.edu.au); exact-URL CDX finds no 200 capture of either. The profiles.sydney.edu.au group has captures only from 2026-05.
- Ranks: the 2017 list prints no title and the 2018-2022 pages print only "Dr"/"Professor"/"Associate Professor" for lecturers; the stage-2 pass takes ranks from the faculty profile pages (`/engineering/people/*.php`, not barred by robots).

## Owner questions
1. 2018H2, 2020H1 and 2022H2 to 2026H1 are UNRESOLVED after the 2026-12-10 gap-closing pass (below). Recommendation: render the live profiles group only for 2026H2 (done) and ask the owner whether to spend Wayback on unit-of-study/Handbook coordinator pages (partial, lecturers only); no complete source exists in the archive.
2. The profiles group shows e.g. "Professor Natalia Ababilova" with position "Lecturer (Education Focused)"; honorific and position are both kept as printed. Recommendation: stage 2 ranks from the position, not the honorific.

## New reviewed files
hierarchy/sydney/reviewed/live-listing-sources.json. Formats appended to tools/listing_formats.py: sydney_it_tables, sydney_it_staff_list, sydney_cs_school_staff, sydney_profiles_group, sydney_cs_any.

## Gap-closing pass (2026-12-10, branch agent/sydney-s1gap, task SYDNEY-S1GAP-1210)
Open half-years before: 2018H2, 2020H1, 2022H2-2026H1 (2018H1 partial). After the first pass: unchanged (see below). After the continuation (Handbooks, unit outlines, centres): 2020H1 and 2022H2-2026H1 are PARTIAL rosters; 2018H2 stays UNRESOLVED.
Robots (D-0141): www.sydney.edu.au robots names only FunnelBack and `*`; the one roster-relevant Disallow is `/engineering/about/our-people/academic-staff/staff-profile.html` (never read). profiles.sydney.edu.au disallows only `*/publications$`. No group names a Claude crawler.
Ladder log:
1. Other copies: exact-URL CDX (www/bare, http/https, three path generations) of school-staff.html, academic-staff.html, people-list.php; prefix CDX of the two about/school-of-* folders. Nothing new in the open half-years.
2. Other pages: school landing pages list only the Head of School; people-list.php (2018-05, 2019-04) is faculty-wide names without school; the faculty academic-staff page (2020-04, 2022-2025) is the empty widget.
3. Publications: university annual reports hold no School roster; no School report located; Handbook/unit pages not reached (Wayback 503/504 on 2026-12-10).
4. Endpoints: prefix CDX of /AcademicProfiles/interfaces/rest/ (3615 URLs): getMembersByCodeAndJobType archived for 31 other org codes, never 5000053030H0000H2800.
5. Per-person: getHrPerson JSON (title, school) archived once per person for about 10 School staff in 2019-2025; archived profile pages are JavaScript shells. One capture per person is not a half-year roster; none built.
Tooling missing: a per-person-URL era format (one slot per person) and a Handbook/unit-coordinator extractor would be needed for any partial roster.

### Continuation (2026-12-10): ladder step 3, live Handbooks and unit outlines
- Live Handbook archive: editions live at rp-handbooks.sydney.edu.au/handbooks/archive/<year>/ (robots 404, no rules; www.sydney.edu.au redirects there). Unit descriptions carry credit points, session and assessment, no coordinators. Faculty handbooks therefore give no staff.
- Live unit outlines, https://www.sydney.edu.au/units/<CODE>/<YEAR>-<SESSION>-<MODE>: field "Coordinator" (and "Lecturer(s)") per session, "Academic unit: Computer Science". Served for 2020-S1 onward; 2019 and 2018 answer 302. 235 unit codes (2019 archive descriptions + 2023 handbook tables) -> 149 unit pages, 1002 Computer Science outlines. Distinct coordinators per half-year: 2020H1 28, 2020H2 34, 2021H1 31, 2021H2 32, 2022H1 32, 2022H2 32, 2023H1 34, 2023H2 37, 2024H1 32, 2024H2 33, 2025H1 36, 2025H2 29, 2026H1 34, 2026H2 35. 23-30 of each also appear in some archived/live School roster. Names only, no emails: hierarchy/sydney/reviewed/unit-coordinator-evidence.json.
- These are partial rosters of teaching academics (adjacent full rosters: 48-50 archived, 72 live). They are NOT in rows.json: school_web.live and live-listing-sources.json date a page by its fetch date, so a past-session outline cannot be dated to its session year without a tool change (a "dated live edition" receipt with an observation date is needed).
- Calendar: archive covers 1851-2008, 1999-2017 only in the library; no School roster. Centre pages (CDHPC, UBTECH/Sydney AI Centre, Algorithms): no member lists. 2018H2: nothing found (no outlines, handbooks without staff).

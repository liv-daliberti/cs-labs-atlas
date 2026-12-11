# Fudan University: stage 1 (sources and captures), 2026-12-10

Task FUDAN-S1-1210, branch agent/fudan-s1. Gate `stage-gate fudan 0 1`: stage 0 pass, stage 1 pass (open 0; `roster_years_open` 1 = 2026). Updated by the gap pass FUDAN-S1GAP-1210 (end of file); the "Open years" section below is the first-pass state.

## Departments and slots
One department: CS = School of Computer Science (计算机科学技术学院, since 2025 the 计算与智能创新学院 site at ai.fudan.edu.cn). The Software School stays merged into CS (owner ruling). SIST, SDS, ISTBI and the Medical College are affiliated units: no slots at stage 1.

## URL eras, formats, fixtures (tests/test_fudan_listing_formats.py, fixtures cut from stored captures)
| slot | URL | window | format | parsed per sample |
|---|---|---|---|---|
| page_id=351 | www.cs.fudan.edu.cn/?page_id=351 (在职教职工名录) | 2016-2019 | fudan_cs_wp_roster_table (name, title; advisor type dropped) | 170 / 171 / 171 |
| cat=132 | www.cs.fudan.edu.cn/?cat=132 (在职教师, pinyin) | 2016H2-2020H1 | fudan_cs_wp_pinyin (names only) | 190 (2017), 178 (2020) |
| 24826 | cs.fudan.edu.cn/24826/list.htm | 2021H2-2025H1 | fudan_cs_webplus_pinyin (names only) | 193 / 185 / 185 |
| zzjs_39692, 50021 | cs.fudan.edu.cn/zzjs_39692/list.htm, /50021/list.htm | 2025-26 | JavaScript pages: 0 from archived static HTML; live page rendered (below) | 0 |
All slots use `fudan_cs_any` (dispatch); the rendered page uses `fudan_cs_rendered_ranked`. Eras were found from links in the 2016 and 2020 homepage captures; the 2022+ `?cat=132` captures redirect to the new homepage and are not used. `?page_id=348` (professors only) is not used. No slot is paged.
Fixes made on the way: (1) `school_web.CHALLENGE` matched `h-captcha` inside `wp-math-captcha` (WordPress plugin CSS) and treated every www.cs.fudan.edu.cn page as a challenge; now `(?<![\w-])h-captcha` with a regression test (reviewed by the coordinator). (2) the roster-table quote must use the page's own spacing: 249 linked names had been dropped as "without quote".

## Captures
Chain 32808227-32808232 (all COMPLETED; first link ended `fudan unplanned slot-halves: 0`). `plan_fetch --check`: 0 unplanned. 19 archived captures parsed, 3,450 rows.

## Rows and distinct people per year (CS, archived captures)
2016 195, 2017 191, 2018 193, 2019 201, 2020 178, 2021 193, 2022 190, 2023 185, 2024 190, 2025 187; 2026: 288 names from the rendered live page (partial, below). 251 distinct names over the archived years, 375 with the 2026 page. Ranks appear only in 2016-2019 (page_id=351 title column) and in the 2026 rendered page; the other years are names only (rank resolved at stage 2, owner ruling).

## Rendered live roster (new reviewed file)
`hierarchy/fudan/reviewed/live-listing-sources.json` (slot zzjs_39692, `rendered_at` 2026-12-10T04:07:37, DOM sha256 4473ea12...). Render job 32808918 (js_render_capture, robots.txt of cs.fudan.edu.cn is a 404 page with no rules, honest UA, one page). The page is titled 师资队伍存档 (faculty archive): 288 names in pinyin blocks, 130 of them also under rank blocks (教授 58, 研究员 6, 青年研究员 3, 副教授 38, 青年副研究员 5, 讲师 21). `complete = false`: it supplies sourced rows (observed 2026H2) but is not claimed as the complete roster. Rows verified with a scratch schools tree (CS_ATLAS_SCHOOLS_TREE) since the reviewed file exists only on the branch: 288 live rows, 3,738 rows total.

## Open years (listing_gaps in the charter)
2020H2 and 2021H1 (no archived roster capture of any URL), 2025H2 (archived pages are the JavaScript redesign), 2026H1 (nothing archived; 2026H2 only the partial rendered page). Gate: only a department with no source fails; `roster_years_open` = 2026.

## Owner questions
1. ai.fudan.edu.cn is the school's current site (robots.txt 404) and is not in the charter host table. Recommend adding it as `live` at stage 2 if the current roster (with ranks) is wanted; it was not fetched.
2. The rendered 2026 page is an archive list (288 names, many departed). Recommend keeping it partial and not using it for 2025H2.

## Gap pass 2026-12-10 (FUDAN-S1GAP-1210, branch agent/fudan-s1gap; owner: no accepted gaps)
Result: **2025H2 closed**; 2020H2, 2021H1 and 2026H1 are **UNRESOLVED** after ladder steps 1-5 (log below); 2026H2 stays partial (rendered live page).

### 2025H2 covered: the teacher feed (step 4)
The stored zzjs_39692 shell loads `sz_main.js`, which POSTs `/_wp3services/generalQuery?queryObj=teacherHome` (siteId 577, rows 999) and fills the pinyin and rank blocks. Prefix CDX `cs.fudan.edu.cn/_wp3services/` (2025-2026) lists the GET form of that endpoint; exact CDX gives ONE copy, 20250831224915 (200, JSON, 287 records, 285 distinct names). New slot `CS teacherHome feed generalQuery (2025-2026)`, format `fudan_cs_wp3_teacherhome` (names only; appended at the end of listing_formats.py; fixture test cut from the stored capture; the stored text view drops repeated rank strings, so a rank cannot be quoted for every person and ranks wait for stage 2). Chain 32820491 (done; plan_fetch `unplanned slot-halves: 0`); links 32820492 and 32820493 cancelled. Rows (overlay tree): 285 new rows in 2025, 4,023 total, 375 distinct people (unchanged). Population: 285 of the 285 are on the 2026-12-10 rendered page (288), 162 of the 187 names of the 2025H1 24826 list and 163 of the 190 of 2024: the feed is the school's whole teacher list (adjunct and staff included), wider than the old pinyin lists. Exact CDX over 2016-2026: no other copy, so 2026H1 stays open. The school's new host ai.fudan.edu.cn (prefix CDX 2025-2026: 2,907 urlkeys) holds a second copy of the same feed with the same date, 20250831002951, so it adds no half.

### 2020H2 and 2021H1: UNRESOLVED, ladder log
1. Other copies. Prefix CDX `cs.fudan.edu.cn/` 2020-07..2021-11, 200s, collapse urlkey: 446 urlkeys (www and bare share one keyspace, so the separate www query was cancelled). None is a roster: no `?cat=132`, `?page_id=351`, `?page_id=348`, `&paged=` form, or `24826`/`txjs` list page before 2021-12 (new Webplus site appears as stylesheets from 2021-10 and the 2021-06-17 homepage). The old site's other faculty pages (`?page_id=17655` 人才计划, 17686 教学名师, 17689 兼职客座, `?cat=121` 研究机构) have no capture in the window. No other column ids of the new site exist before 2021-12.
2. Other department pages. English site People pages fetched from the 2020-07-02 crawl (`/en/?cat=148` People, 149 Staff, 150 Professors/Doctoral Supervisors, 151 Visiting Scholars): all four are empty shells (the lists load by script), 0 names. Chinese old-site posts (`?p=`, crawls 2020-08/09/10/11) are news, not rosters.
3. Dated publications. The live gsao.fudan.edu.cn 简章目录 list (robots 404) keeps every edition: the 2021 entry catalogs are dated 2020-09-24 (硕士 院系和专业一览表), 2020-12-18 (博士 专业目录) and 2020-12-25 (博士 院系和专业一览表); the 2022 ones 2021-09-15, 2021-12-14. All sit in 2020H2 or 2021H2, none in 2021H1. The 专业目录 pages are `gsas.fudan.edu.cn/bszsml2021/index.html` and `sszsml2021`: gsas is a login system (robots.txt answers 302 to /logon; archived CDX: 20 urlkeys, only the shells, the logon form and no data); not used. The 院系和专业一览表 pages list programmes, not supervisors. cs.fudan.edu.cn 招生信息 notices (24753 list pages 4-6) are admission rules and candidate lists, no supervisor list. No Shanghai Key Lab or institute member page was found for those halves in the CDX.
4. Data endpoints: none for these halves (the old site is server-rendered).
5. Per-person profiles (partial, not a roster): 2021H1 has four archived person pages (`?page_id=2004` 2021-04-18; English `?page_id=2966` 2021-04-18, `1883` and `2019` 2021-05-18); 2020H2 three (`~lmwang` 2020-09-24, English `?page_id=2089` 2020-07-24, `2303` 2020-08-04). Covering either half this way would need profile captures for ~190 people, which the archive does not hold; not built (no profile tooling here).
Verdict: both halves UNRESOLVED. The 2021-12 and 2020-06 captures bracket them (178 and 193 names), so a roster exists in principle but no copy of it does.

### 2026H1 UNRESOLVED; 2026H2 partial
No second copy of the feed (cs and ai hosts both only 2025-08-31); zzjs_39692, 50021 and the new ai.fudan.edu.cn roster pages 53161 (20260207), 53162 (20260307, fetched: shell, A-Z letter blocks empty) and 53163 are shells in every archived copy. Step 5 is the only route: the ai.fudan.edu.cn prefix CDX lists per-person pages `ai.fudan.edu.cn/<slug>/list.htm` (87 slugs whose first capture falls in 2026H1, mostly 2026-05-22; more may have later copies) against 285 people of the 2025H2 feed, i.e. a partial roster of roughly a third. It needs the profile-page tooling (not built here). 2026H2: the rendered live page (288 names, partial, unchanged).

### Robots verdicts (D-0141)
cs.fudan.edu.cn live robots 404, no rules; www.cs.fudan.edu.cn archived robots.txt (20210418033039) read: `User-agent: *` with Disallow of /wp-admin/, /wp-content/, /wp-includes/, comment-page, replytocom and ?s= only, no crawler named; gs.fudan.edu.cn, gsao.fudan.edu.cn and ai.fudan.edu.cn live robots 404 (ai archived robots not read: its archived pages were used only to look at shells and to list slugs) (no rules; read for discovery only, none is a charter roster host and none supplies a row); supervisor.fudan.edu.cn robots 404 (not used); gsas.fudan.edu.cn robots redirects to a login, no archived robots: not used (one header-only probe of its catalog page was sent before this was seen; no body read). Nothing names our crawler. No contact data was read or stored.

### Per-person profile needs (step 5) and dated PDFs
Halves that would need per-person profile pages: 2026H1 (ai.fudan.edu.cn slugs, about 87 of 285 people archived), and, with far thinner archives, 2020H2 (3 people) and 2021H1 (4 people). Dated-evidence manifest: no PDF or catalog with supervisor names was found, so no entry in `hierarchy/fudan/reviewed/dated-evidence.json` (none created).

### Mechanics
Overlay tree for rows and gate (`CS_ATLAS_SCHOOLS_TREE=scratch/fudangap_tree`, reviewed linked to this worktree); the shared schools/fudan files were not rewritten (mtime of listings/derived unchanged). Discovery fetches (CDX, a few Wayback captures, live pages of cs, gs, gsao, ai) went through the kit into the shared school-captures cache. Scratch files `scratch/fudangap/fudangap_*`.

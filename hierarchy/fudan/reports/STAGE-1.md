# Fudan University: stage 1 (sources and captures), 2026-12-10

Task FUDAN-S1-1210, branch agent/fudan-s1. Gate `stage-gate fudan 0 1`: stage 0 pass, stage 1 pass (open 0; `roster_years_open` 1 = 2026).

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

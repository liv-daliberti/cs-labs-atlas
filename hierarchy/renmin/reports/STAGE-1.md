# Renmin University of China: stage 1 (sources and captures), 2026-12-10

Task RENMIN-S1-1210, branch agent/renmin-s1. Gate 0 and gate 1 pass (run with an overlay tree whose `reviewed` points at this worktree).

## Departments and slots
- CS (School of Information, info.ruc.edu.cn): PHP site 2016-2022H1 (`academic_faculty.php`, bare page plus `?teacher_dept=0&teacher_type=3&page=2..4`, one listing_group); CMS 2022H2- (`jsky/szdw/ajxjgcx/bx/bx1/index.htm`). Format `renmin_info_faculty` (title from `（教授）` in the name, or the active 职称 tab of a rank-filtered page; a specialty tab is never a rank).
- AI (Gaoling School of AI): `ai.ruc.edu.cn/academicfaculty/index.htm` 2019-2023H1, `student/tutorGroup/index.htm` 2019-2024, `gsai.ruc.edu.cn/addons/teacher/index/tutor.html` 2021H2- (supervisor group), `.../index.html` 2024- (full teacher list). Format `renmin_ai_faculty`. gsai.ruc.edu.cn does not resolve from the login host: wayback-only; archived robots.txt 2022-2024 is `User-agent: *` with an empty Disallow, none in 2021, 2025, 2026.
- Fixtures: `tests/test_renmin_listing_formats.py` (six tests, real captures trimmed). Chain 32815193..32815199 plus a replan link 32820957.
- Not slotted: the `adszycx` supervisor-by-specialty pages (card pages per specialty and degree, no titles, redirect chains of 7 specialties x 2 degrees), `jsky/rtjs` (retired faculty).

## Rows and people (tools/listing_rows.py with the live manifest)
| dept | half-years with rows | people (distinct) |
|---|---|---|
| CS | 2016H1-2022H1 (professors only, partial), 2025H2, 2026H1 (20, unfiltered, no titles), 2026H2 live (87, all ranks) | 106 |
| AI | 2019H2-2020H2 (7-9), 2021H2-2023H1 (16-20, supervisor group), 2024H1-2026H1 (26-27, full list) | 28 |

Live 2026H2 CS: `reviewed/live-listing-sources.json`, rank pages 教授 35 + 副教授 42 + 讲师 11 = 88 source entries (87 distinct names), read 2026-12-10 with a 2 s delay; 师资博士后 is an empty page.

## Open half-years (UNRESOLVED unless noted; ladder log)
- CS 2016H1, 2019H1, 2021H1-2022H1: PHP professor pages 2-3 not archived (page 1 = 8 of 22-25). CS 2017-2018: page 4 not archived before 2020-11. All PHP years: professors only (other ranks load by AJAX, teacher_type=1/2 no capture). Partial.
- CS 2022H2-2025H1: no roster capture. Step 1 (copies): `jsky/szdw/index.htm`, `ajxjgcx/index.htm` are redirect stubs; no capture for rank or department pages. Step 2: `xygk/jgsz` (organisation page, 2022H2-2026H2) not sampled; `Home/Faculty` (English CMS, 2022H2-2025H2) is a redirect stub. Step 3: dated 招生目录 PDFs and annual reports not tried (needs PDF tooling and a dated-evidence manifest). Step 4: the English `faculty.php` (2016-2020H1) fills from POST `api/faculty.php`: nothing archived. Step 5: profile-evidence tool not yet available.
- CS 2025H1: no capture; 2025H2 and 2026H1 are the unfiltered first page (20 of ~88, no titles).
- AI 2019H1: homepage only (founding month unconfirmed). 2021H1, 2022H1 (academicfaculty capture is a redirect stub to gsai; gsai root has no 200 capture), 2023H2, 2026H2 (gsai wayback-only, last capture 2026-04/06). 2021H2-2023H1 hold the supervisor group only.
- Fetched pages total: no new chain beyond one replan link (cached captures).

## Owner questions
1. CS 2022H2-2025H1 has no archived roster: accept profile-page evidence (ladder step 5) when the shared tool lands, or PDF 招生目录 editions? Recommend both, profile pages first.
2. AI founding month (2019H1): needs an archived intro page; recommend one CDX probe of `ai.ruc.edu.cn/overview/intro/index.htm`.

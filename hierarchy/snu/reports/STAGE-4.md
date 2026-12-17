# SNU stage 4: appointment periods

## First pass (claude-s4-1210 chain 2026-12-11; collected and reviewed by claude-s4-1217 2026-12-17, D-0187)

`tools/periods_school.py` fetch, extract, gaps, extend, truncated and deep, then deep again for PIs whose Wayback lookups failed.

- Extracted periods: 14; 7 kept after reading every quote.
  - Removed 6 periods (Nam Soo Kim, Jong-Ho Lee, Sun Kim, Jungsuek Oh, Byoungyoung Lee, Javier Cha). Each quoted the Graduate
    School of Data Science page about Dr. Wen-Syan Li ("joined ... as a Full Professor in March 2020"), not the PI.
  - Removed U Kang 2018. The quote is a list of dated news items about awards, not an appointment statement.
  - Taekyoung Kwon: start 2008 -> 2004. His CV line "Feb. 2004 - Mar. 2008: Assistant Professor, Seoul National University"
    is the earliest SNU faculty year.
  - Kept: Chung-Kil Hur 2013, Bongki Moon 2013, Wen-Syan Li 2020, Hyunwoo Park 2021, Yong Lim 2015 (School of Law CV),
    Kyung-Boon Lee 2022 (associate professor, College of Medicine; 2019-22 clinical faculty is not professor rank).
- Gap years closed by dated listings and profile captures (census-overrides `periods`, reviewed `periods_school_gaps`): 7 PIs.
- Gate 4 after the pass: 30 open (29 UNRESOLVED gap years, mostly 2018). Next: the source ladder (D-0143).

## Source ladder (D-0143, 2026-12-17, claude-snu-s4l-1217, task SNU-S4L-1217)

Gate 4 on the worktree: 30 open before, 7 open after (all UNRESOLVED gap years). All Wayback pages were fetched through the kit
(`school_web`, shared slot); every cited sha256 is in `schools/snu/raw/school-captures.sqlite` (tables `captures` or `live`).

**CSE 2018 (no archived roster page).** The prefix CDX of cse.snu.ac.kr for 2018 (77 urls) holds no /people/faculty page, but the
2018 site has other dated department pages, and the College of Engineering directory (eng.snu.ac.kr/professor, 5 professors per page,
department and rank shown) is archived for pages 1-8 in Korean order (2018-04-11) and English order (2018-03-25 / 2018-05-25).
- Closed with `profile_capture` (2018 CSE /professor/<name> page: "홈 › 구성원 › 교수진 › <name> <rank>"): Kunsoo Park, Srinivasa Rao Satti,
  Hyeonsang Eom, Heon Young Yeom, Jae W. Lee, Byung-Gon Chun.
- Closed with `department_page_same_year` (dated CSE homepage news of 2018-10-11 naming "Prof."/교수): Kwangkeun Yi, Soonhoi Ha,
  Jaejin Lee (also Park, Chun), Jehee Lee.
- Closed with the engineering directory (소속 컴퓨터공학부, 지위 교수/조교수): Myung-Soo Kim, Gunhee Kim, Sun Kim (new period 2016-, his
  misread period was removed in the first pass), Chong-kwon Kim, Jihong Kim, Hyoung-Joo Kim; Yanghee Choi (English directory,
  "Full Professor", 2018-03-25).
- Closed with the 2018 CSE laboratory page ("교수: <name>"): Sungjoo Yoo, Chang-Gun Lee.
**GSDS 2022.** gsds.snu.ac.kr/faculty/ captured 2022-01-16 (full-time faculty list with ranks) closes Hyung-Sin Kim, Joonseok Lee and
Seunggeun Lee. 박상민: gsds.snu.ac.kr/snu__professor/sang-min-park/ captured 2022-08-16 ("박상민 Professor") closes 2022 (gap_year_evidence).
**AIP 2024.** 박건웅: his own AIP profile (live 2026-12-09) states "2022-현재 Assistant Professor, Department of Statistics, Seoul National
University": a dated career span with rank (D-0151, `profile_career_span`), covering 2024.

**Still UNRESOLVED (7), with the ladder log in each PI's `gap_ladder`:**
| PI | year | tried |
| --- | --- | --- |
| Bernhard Egger, Wha Sook Jeon, Sang Lyul Min, Byung-Ro Moon, Yeong Gil Shin | 2018 | CSE home/news/labs/groups/professor pages, news.xml, engineering directory pages 1-8 (ko, en): none names them. Min, Jeon, Shin are now emeritus: a retirement date closes only the end of a period, not a 2018 gap inside it (D-0146). |
| 박상민 | 2023 | GSDS 2023 lists (people/faculty, people/principle), AIP 2023 lists omit him; own pages 404 or carry no years. |
| 이교구 | 2024 | AIP lists of 2024-09-15 and 2024-10-06 omit him; own profile "2009-현재 Assistant, Associate Professor, Professor" has no per-rank years; marg.snu.ac.kr 2024 captures are redirect stubs. |

Not reachable: the 서울대학교 요람 (annual catalog) and SNU main-host news (snu.ac.kr, now.snu.ac.kr) for 2018 were not searched; the
College of Engineering directory pages beyond 8 are not in the Wayback.

## Source ladder round 2 (D-0143, 2026-12-17, task SNU-S4L2-1217)

Open 7 -> 4. Closed: Egger 2018 (own page csap.snu.ac.kr/bernhard, capture 2018-01-13, "associate professor" in CSE); Lee Kyogu 2024 (AIP profile capture 2024-09-15, "Professor"); Wha Sook Jeon 2018 (own CSE emeritus page: Professor, service period 1999-2025; borderline, flagged for owner). Still open: Min, Moon, Shin 2018 and Park Sang-min 2023; each gap_ladder lists what was searched. www.snu.ac.kr is barred by a ClaudeBot robots rule.

## Searched-no-source sweep (claude-snu-sns-1217, 2026-12-17, D-0191)

Two ladder rounds (round 1 and round 2 above) searched every open year and logged each source kind in `gap_ladder`; no extra round was run.
Marked searched_no_source (rounds 2): Sang Lyul Min 2018, Byung-Ro Moon 2018, Yeong Gil Shin 2018, 박상민 2023. Their papers of those years are not admitted.
Owner note: Min's emeritus page gives a service period 1992-2020 with no rank; a ruling that a service period without a rank proves the years would close his 2018 (and Shin's, Moon's if similar pages appear).

# renmin: Stage 4 (appointment periods)

Owner takeover 2026-12-18 (D-0187, 'take over any stage 4 work ... get to 105'), coordinator claude-s4-1217. Rulings D-0211 (dated defence notices, past-post wording, undated 荣退 pages) and D-0212 (dated name-only own profile).


## Source ladder (D-0143, 2026-12-18, prep round 1, claude-s4-1217)

Base: main fca1c71dc08d (see BASE.txt). Gate 4 on the copy: 18 open before (all "no period": a department-wide hole in 2023-2024, 2021-2025 for ten of them), 9 open after (all UNRESOLVED gap years, none "no period"). The school had no census-overrides-school.json on main; the copy's file is new and holds only these 18 names (stage-3 work on the AI names lives in the renmin-s3 worktree file; merge per PI).

### Why the department lists could not close it
info.ruc.edu.cn rosters 2022-07..2025-10 are JavaScript stubs in every Wayback capture (jsky/szdw/ajxjgcx/*, szdw/index, adszycx/bssds, sssds: 148-172 bytes). The new-CMS rank pages bx/js, bx/bx1 are first archived 2025-10-26. Supervisor lists and admissions catalogues are only on those stub pages or in PDFs not on the host (rcpy/bss, xsxss, gcss are 1216-byte redirect stubs live). No admissions catalogue naming supervisors by year was found.

### Sources that closed years (all live fetches by the kit, plus one Wayback capture)
1. School news site, dated items naming the PI with a professor title (D-0151): xwgg/xyxw (15 list pages, 2022-11 to 2026), xwgg/xygg, kydt, jzxx, rcpy/jygg lists; about 500 article bodies 2021-2025 read, 18 names scanned. Kind school_news_item.
2. Own live profile pages on info.ruc.edu.cn stating a dated career span with rank to the present (D-0151, kind profile_career_span): 李翠平 (2011.07-现在 教授), 李德英 (2006.06-至今 教授), 程絮森 (2019.12-至今 教授), 许伟 (2020.08-今 教授), 柴云鹏 (2021-今 教授), 金琴 (2013.01-今 教授, no department named; her CS listings before and after the gap are the same department).
3. 石文昌 2023: own profile, Wayback capture 20231108215940 (kind profile_capture).

### Closures by PI and year
| PI | years proven | kinds | still open |
|---|---|---|---|
| 陈红 | 2023, 2024 | school_news_item | closed |
| 杜小勇 | 2023, 2024 | school_news_item | closed |
| 何军 |  |  | 2023, 2024 |
| 李翠平 | 2023, 2024 | profile_career_span, school_news_item | closed |
| 李德英 | 2021, 2022, 2023, 2024 | profile_career_span | closed |
| 梁循 | 2022, 2023, 2024 | school_news_item | 2021, 2025 |
| 孟小峰 |  |  | 2021, 2022, 2023, 2024, 2025 |
| 石文昌 | 2023, 2024 | profile_capture, school_news_item | 2021, 2022, 2025 |
| 王珊 | 2023 | school_news_item | 2021, 2022, 2024, 2025 |
| 杨小平 | 2023 | school_news_item | 2021, 2022, 2024, 2025 |
| 左美云 | 2022, 2023, 2024 | school_news_item | 2018, 2025 |
| 梁彬 | 2023, 2024 | school_news_item | 2021, 2022, 2025 |
| 陈跃国 | 2023, 2024 | school_news_item | closed |
| 张孝 | 2022, 2023, 2024, 2025 | school_news_item | 2021 |
| 程絮森 | 2023, 2024 | profile_career_span, school_news_item | closed |
| 金琴 | 2023, 2024 | profile_career_span, school_news_item | closed |
| 许伟 | 2021, 2022, 2023, 2024, 2025 | profile_career_span, school_news_item | closed |
| 柴云鹏 | 2023, 2024 | profile_career_span, school_news_item | closed |

Fully closed (9): 陈红, 杜小勇, 李翠平, 李德英, 陈跃国, 程絮森, 金琴, 许伟, 柴云鹏. No period entries were written; every gap year is a gap_year_evidence item, so the gate reads them as contiguous listings (D-0149).

### Still UNRESOLVED (9) and what is known
- 何军 [2023, 2024]: on the 荣退教师 (retired faculty) page captured 2023-12-04 (sha 806004aec32f) and later; listed 教授 2022-04. No article names him in 2023-2024; a 2025-11 defence notice names him as 导师. No retirement year stated anywhere found.
- 王珊 [2021, 2022, 2024, 2025]: also on the 荣退教师 page; 2023 closed by 2023-01-19 "我院王珊教授喜获2022年CCF最高科学技术奖". Other mentions are past-tense ("曾任信息学院院长", "前任院长") and were held, not applied.
- 杨小平 [2021, 2022, 2024, 2025]: on the 荣退教师 page; 2023 closed by "信息学院原副院长杨小平教授" (2023-10-02); both retirees are listed 教授 on the live rank page 2026-12-10.
- 孟小峰 [2021-2025]: no article names him with a title. Doctoral defence notices (信息学院博士学位论文答辩信息公示) name him as 导师 in 2023-09, 2024-11, 2025-05, but no professor title (not applied).
- 梁循 [2021, 2025]; 石文昌 [2021, 2022, 2025]; 梁彬 [2021, 2022, 2025]; 左美云 [2018, 2025]; 张孝 [2021]: 2021-2022H1 sit in the old PHP era, whose pages 2-3 are not archived; 2025 has no roster and no dated item with the title.
- D-0191 marks: none. Round 1 only; two logged rounds per year are required first.

### Not reached
- Wayback per-person profile captures 2023-2024 for 杜小勇, 许伟, 左美云, 陈跃国 (js2/js_5 URLs, CDX rows listed in work/cdx_jsky.txt) were queued but the shared archive slot was in a long cooldown (one capture per about 10 minutes); stopped after 石文昌. They were redundant (those years are closed by news).
- Old-era (2021-2022H1) academic_professor.php?teacher_id=N profile captures for the six PIs open in 2021-22: not queried; the right round-2 target.

### Owner questions
1. Accept a dated doctoral-defence notice that names the PI as 导师 (school host, unit 信息学院) as proof of an active ladder appointment that year? Closes 孟小峰 2023-2025 and part of 梁循, 梁彬, 何军 2025. Recommend yes for years where the PI has listings before and after; it is the school's own dated statement of a doctoral-supervisor role, which RUC reserves to professors.
2. 何军, 王珊, 杨小平 sit on the retired-faculty page with no stated retirement year. Recommend: do not end their periods without a dated statement; run round 2 on the old-era profile pages and the 荣退 announcements, then D-0191.

## Source ladder, round 2 (D-0143, D-0211, 2026-12-18, prep round 2, claude-s4-1217)

Gate 4 on the copy: 9 open before round 2 (26 gap years), 1 open after (梁循 2021), 7 PIs closed as searched_no_source (D-0191, rounds 2), 125 contiguous. Main's renmin census-overrides-school.json now exists (commit 9e1c79e52, after BASE fca1c71dc08d): merge the copy's entries per PI, do not overwrite the file.

### Closures by source (new gap_year_evidence items)
| Source | PI-years | Kind |
|---|---|---|
| Defence notices on the school host, D-0211(1) (rosters list the PI in 2020 and 2026): 2024-11-14 xwgg/xygg, 2025-05-09 rcpy/bss/pyfa3 | 梁循 2025; 孟小峰 2024, 2025; 梁彬 2025 | school_defence_notice |
| News item with the title and a past post, D-0211(2): 2022-12-28 "前任院长王珊教授"; 2021-10-25 recruitment notice "国家级教学名师王珊教授，曾任信息学院院长" (borderline: department-strength sentence) | 王珊 2022, 2021 | school_news_item |
| News item 2025-12-16 "委员王珊教授" (round 1's scan found it but it was not built) | 王珊 2025 | school_news_item |
| Old-era own profile, academic_professor.php?teacher_id=N, Wayback id_ captures (final URL = capture URL) | 孟小峰 2021 (62, 2021-04-15); 石文昌 2021 (63, 2021-04-15), 2022 (63, 2022-05-18); 梁彬 2021 (27, 2021-04-15, rank but no unit printed; D-0151 same-department rule); 张孝 2021 (36, 2021-04-15); 杨小平 2021 (80, 2021-04-15, 教授 and 系主任) | profile_capture |

Fully closed in round 2: 张孝 (2021). Round-1 closures stand. 何军 2025 needs nothing (not a gap); his 2025-11-17 defence notice is not needed.

### D-0191 marks written (rounds 2; each year logged in gap_ladder)
何军 2023, 2024; 孟小峰 2022, 2023; 石文昌 2025; 王珊 2024; 杨小平 2022, 2024, 2025; 左美云 2018, 2025; 梁彬 2022.
What round 2 tried for them, all without a dated source: (a) news/notice lists re-read in full for any mention (past-tense and title-less mentions found: 王珊 2024-06 "信息学院原院长...王珊" and 2024-04 "王珊、杜小勇...专家" without title; 左美云 2025-09-16 honours list without title; 石文昌 2025-03/05 author and speaker lists without title; 孟小峰 2023-09-28 "指导老师：孟小峰" in a student-paper item; none carries a professor title or a defence-notice 导师 role in the year); (b) the defence/opening notices 2022-11 to 2025-11 (6 defence pages, 1 opening notice): the 2022-autumn, 2023-spring and 2024-spring pages do not name 何军, 孟小峰, 石文昌, 王珊, 杨小平 or 左美云 (autumn 2023 has no notice in the lists); (c) the 荣退教师 page (first capture 2023-12-04) and the two retiree profile captures (王珊, 杨小平, 2024-05-20): no retirement year, so no period end (D-0211(3)); the news and notice lists hold only obituaries of other retirees; (d) old-era profile CDX: the prefix query for academic_professor.php 2021-2022 (110 captures) has no capture for 王珊 (teacher_id 150) or 何军 (58) and, for 左美云 (81) in 2018-2023, only 2021-04-15; the 2018 roster page 4 (left of 左美云) has no capture; (e) other columns of the school host (yyzj1/yyxw, dwjl/*, xsfz/*, xygk/*): list pages are empty stubs or hold no title-bearing mention in the open years.

### Held, not applied (decision needed)
- 梁循 2021 (still UNRESOLVED): own profile capture 2021-04-15 (teacher_id=79, sha 50b1ef3a1730...) prints his courses (经济信息管理系 and 计算机系 doctoral courses) but no rank and no unit line. Recommend accepting it as a dated name-only own page of the same department (D-0203(2) analogue); otherwise D-0191 mark with rounds 2.
- 王珊 2021 (the 2021-10-25 recruitment sentence) is applied but borderline; the alternative is to move 2021 to the D-0191 marks.

### Failures and costs
The shared Wayback slot answered one request per about 10-20 minutes: 1 prefix CDX (110 rows) and 7 captures took about 4 hours; the per-id CDX run (9 queries) was stopped after the first and replaced by the prefix query. Not fetched (all would be redundant or have no capture): 梁循 79 2022 captures (2022 already closed), 孟小峰/梁彬 2022 (no 2022 capture of ids 62 and 27 in the CDX).

### Owner questions
1. D-0191 marks stop papers of the marked years being admitted (R-PAP-28/37). For 何军 2023-24 and 王珊/杨小平 2024-25 the likely truth is retirement with no dated announcement; recommend keeping the marks (fail closed) and revisiting if a dated retirement notice appears.
2. 梁循 2021: accept the title-less own page (recommend yes) or mark.

## Coordinator review (2026-12-19)

- All 53 evidence items re-verified against the renmin stores (Wayback and live captures).
- 梁循 2021 closed under D-0212 from his 2021-04-15 own-profile capture (teacher_id=79).
- Prep entries were unioned per PI onto main's file (8 stage-3 home-department entries from claude-s3-1216); no PI was in both.
- Gate 4 passes: contiguous 126, searched_no_source 7.

# PKU stage 4

## Source ladder (D-0143, 2026-12-11)

Gate 4 before: 70 open PIs (79 PI-years). After: 14 open PIs (14 PI-years, all 2018). 56 PIs closed by 60 reviewed
`override_period_ladder_pku_*` periods (one evidence item per gap year, each proving only that year).

Closed, by department-year (all CS School, stored captures only):
- 2021 (29 PIs): the 2021-06-13 capture of cs.pku.edu.cn/szdw1/jyxl.htm carries the dated 教研系列 list grouped by research institute
  (101 rows with titles). Stage 1 parsed only its paged name list; the institute block names everyone. Kind department_roster_other_copy.
- 2023 (31 PIs): the 2023-03-23 capture of the same page; the Dec 2023 ALL.htm captures (listings store) for those it lacks;
  陈宝权 via the SIST list sai.pku.edu.cn/szdw/zzjs.htm 2023-11-30 (2023) and 2024-08-18 (2024).
- 2024 (7 PIs: 肖臻 谢冰 谢涛 熊瑞勤 王腾蛟 王亦洲 王厚峰): the alphabetical pages amz/X.htm (2024-06-23) and amz/W.htm (2024-07-18),
  newly captured into school-captures.sqlite (CDX found them; ALL/3.htm and ALL/4.htm have no 2024 capture).
- 2023 张杰: amz/Z.htm 2023-12-02 (newly captured).
Binding: identical CJK name inside one list only; two-character names (e.g. 张伟 张杰 张昕 刘扬) required exactly one row in that list,
a consistent institute and a title consistent with the neighbouring-year rows.

Still UNRESOLVED (14 WICT PIs, year 2018): 肖建国 彭宇新 郭宗明 陈晓鸥 赵东岩 周秉锋 万小军 穆亚东 高良才 刘家瑛 孙薇薇 连宙辉 张行功 胡玮.
Step 1: no 2018 capture of the WICT team list (CDX: 2016-10, 2017-09, then 2019-01). Step 2: the 2018-08-22 home page links the
list only as /index.php?s=/Home/Team/lists.html, which has 0 CDX rows. Steps 3-4: no dated source stored.
Not tried: graduate supervisor lists and catalogs outside the stores.

## Source ladder round 2 (D-0143, D-0151, 2026-12-11)

Gate 4 open: 14 before, 12 after (all WICT, year 2018).

Closed by own-page dated career spans with rank (kind `profile_career_span`, D-0151), reviewed periods:
- 彭宇新 (`https://mipl.pku.edu.cn/pengyuxin/`): "2010年8月-2017年8月任北京大学教授，2017年9月至今任北京大学二级教授".
- 连宙辉 (`https://wict.pku.edu.cn/zlian/`): "08/2015~01/2026, Associate Professor, Wangxuan Institute of Computer Technology, Peking University".
Both pages were stored by the kit on 2026-12-11 and name the school but, for 彭宇新, not the institute; his WICT listings before and after 2018 make the department the same (D-0151).

Tried and not usable: 刘家瑛's own page (`39.96.165.147/people/liujiaying_profile.html`, "Associate Professor ... 08/2012 - 07/2025") is stored only in the labpage store and the host is an IP with a self-signed certificate (robots fetch fails), so the kit refuses it; 胡玮's page has only "04/24/2017: Join Peking University as Assistant Professor" (no span, not usable); `wict.pku.edu.cn/{liujiaying,muyadong}/` are 404; web searches for the other homepages found nothing.
Graduate supervisor lists and the CS school's 2018 list: no 2018 capture of a list naming WICT PIs in the stores.
Wayback CDX prefix queries for www.icst.pku.edu.cn/team/ and /xztd/ in 2018 were sent through the kit but the archive answered only 503 back-offs; stopped, nothing fetched. Still to try: those two queries (per-person pages content_NNN.htm may have 2018 captures).

## Source ladder round 3: dated news items (D-0143, D-0151, 2026-12-11)

Gate 4 open: 12 before, 7 after (all WICT, year 2018).

The live WICT news channel (wict.pku.edu.cn/xwgg/xwdt/2018/, index plus four more pages, 97 item pages; robots 404 = no rules; fetched through the kit's live())
prints each item's date in its meta tag. Closed by a 2018 item naming the PI with a professor title (kind `news_item`, reviewed periods):
- 肖建国: 2018-06-01 (ISO/IEC IRG meeting) "计算机所肖建国教授".
- 郭宗明: 2018-06-01 same item "郭宗明研究员介绍了计算机所..." (also 2018 items calling him 所长/教授).
- 赵东岩: 2018-06-19 "赵东岩研究员团队" (national knowledge-service pilot).
- 万小军: 2018-09-17 "研究所研究员万小军团队牵头" (a 2018 item).
- 刘家瑛: 2018-01-25 (MOOC award item) "刘家瑛，博士，副教授".

Still UNRESOLVED (2018): 陈晓鸥 周秉锋 穆亚东 高良才 孙薇薇 张行功 胡玮. Their 2018 items (conference reports, EMNLP/ACM MM/SIGGRAPH Asia) say only "老师" with no title,
which does not prove a rank. 2018 notices (tzgg, 4 items): none. The WICT team detail pages are script shells (no profile text). 穆亚东 appears in no 2018 WICT item.
Not tried: 2018 graduate supervisor notices on cs.pku.edu.cn / grs (Wayback, slow); web searches for the other homepages found nothing in round 2.

## Searched-no-source sweep (D-0191, 2026-12-17)

Gate 4 before: 9 open (round 3, the 2018 news-item round, cherry-picked from agent/pku-s4l3, which was not yet on main, takes 12 to 7 WICT PIs; 孙俊 and 邹磊 showed as "no period", the same 2018 WICT gap with no ladder log). After: 0 open.

**Extra round.**
- 邹磊 2018 closed (kind `news_item`): the stored WICT item of 2018-06-20 "北大计算机所的邹磊教授受聘为大数据分析与应用技术国家工程实验室技术委员会委员" (also items of 2018-05-10 and 2018-10-18 call him 教授). Round 3's name list had missed him.
- Wayback CDX prefix queries for 2018, the "still to try" of round 2, through the kit: `www.icst.pku.edu.cn/team/`, `/xztd/`, `/index.php` (the Team CMS routes) and `wict.pku.edu.cn/` all answered 200 with no rows. No 2018 capture of the WICT team list or any per-person page exists.
- 孙俊: not named in any of the 97 2018 news items; his xstd_01 detail page is an undated live profile (教授, no span).

**Marked SEARCHED_NO_SOURCE (2018, rounds 4: department-year CDX, own pages and graduate lists, news items, this prefix round):** 陈晓鸥, 周秉锋, 穆亚东, 高良才, 孙薇薇, 张行功, 胡玮 (2018 news items call them only "老师", no title) and 孙俊 (named in no 2018 source). Each has the 2018 log in `gap_ladder`.

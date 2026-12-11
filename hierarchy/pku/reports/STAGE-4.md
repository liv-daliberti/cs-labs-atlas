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

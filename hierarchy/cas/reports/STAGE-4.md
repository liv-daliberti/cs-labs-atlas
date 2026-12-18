
## 2026-12-17 periods for census additions with no listing year (D-0189, D-0195, D-0198) - chunk 1

Reviewed periods (`s4_addperiods_20261218`), every start from a stored copy; orcid.org was not contacted.

- Own stored ORCID employment rows (D-0195): 36 PIs, start years 2000-2024, with the row's own end year where the PI left CAS (Bo Gao 2017, Jiaming Xu 2022, Rui Han 2018, Shigang Li 2018, Yong Liu 2021, Yuqing Zhu 2020, Junliang Xing 2022, Zheng Lian 2025, Alexis Pengfei Zhao 2024). English "Assistant/Associate Professor" row titles are taken as the grades the census admitted.
- Own stored ORCID biographies: Gang Xiong 2009, Jie Tian 1997 (his employment row says 1987; the explicit professor statement is used), Ning Yang 2020 (research assistant professor, research basis).
- Own homepage career spans (D-0151): Shijie Jia 2017, Wei Gao 2008, Jian Liang 2021, Zhen Lei 2013, Zidong Du 2016, Xiangyu Zhu 2017 (research basis), Libo Huang 2026 (research basis, derived from the end of the previous post), 张铁林 2022 (PI group leader, research basis).

## 2026-12-17 chunk 2 (Wayback readings) and what stays open

- Shimin Chen 2013 (own page, Wayback 2022-06-30: "In 2013, I joined ICT CAS"), Cheng-Lin Liu 2005 (own page, Wayback 2016-03-09: "From 2005, he has been a Professor at the NLPR"), Dong-Ming Yan 2013 (own page working-experience line).
- 33 PIs stay open with `why_no_period`: 9 whose stored ORCID record names the post but no rank with a start year (D-0195; ORCID has no Wayback history), and 24 own pages that state the current post without a year. Wayback CDX for 5 of the pages was read (Di Yao, Fei Sun inconclusive); the rest were queued behind the shared slot (about 7 minutes per request) and not read.

## 2026-12-18 round 6: no-listing-year PIs (D-0189, D-0199, D-0202)

- D-0199 rung 3 from the PI's own stored ORCID biography (D-0202(1); fetched 2026-12-15, orcid.org not contacted; the ORCID record is not archived by the kit, so no earlier dated copy exists): Cheng Liu, Heng Wu, Xiaolong Jin, Xiaolong Zheng, Yujun Zhang, Zhongzhi Shi, Wenji Mao, Chunjie Luo, each start 2026 (lower bound: earliest dated source is our capture). Where an ORCID employment row for the institute carries a start date but no role title (Cheng Liu 2018, Heng Wu 2014, Xiaolong Jin 2010) it states no rank and is not used.

### Round 6 results (2026-12-18)

All 33 no-listing-year PIs worked; 32 now have periods, 1 stays open.

- D-0199 rung 3 from the stored own ORCID biography (D-0202(1)): Cheng Liu, Heng Wu, Xiaolong Jin, Xiaolong Zheng, Yujun Zhang, Zhongzhi Shi, Wenji Mao, Chunjie Luo (start 2026, lower bound).
- Yunji Chen 2007 (own homepage, Wayback 2011-08-24, career span). Libo Zhang 2017 (UCAS profile, Wayback 2022-01-16, 助理研究员 span, D-0202(2)). Ruiping Wang 2012 (own page, Wayback 2022-08-15, dated Assistant Professor span).
- Rung 2, earliest Wayback capture of the PI's own page naming a qualifying post (lower bound): Yan Cai 2014, Jing Liu 2017, Xueqi Li 2021, Yixuan Cao 2021, Changde Du 2022, Liang Pang 2023, Fu Song 2023, Ji Qi 2024, Qi Cao 2024, Di Yao 2024, Xiang Ling 2024, Zhiyong Yang 2024, Jiwei Yan 2024, Fei Sun 2024, Yang Liu 2025, Jie An 2025, Yaojie Lu 2025, Jiahao Li 2026, George Barmpalias 2021, Huiguang He 2015 (NICA group leader, non-ladder basis, D-0198/D-0200).
- Rung 3, no Wayback capture exists: Xianyang Li 2026.
- Open: 丁世飞 (his stated CAS post is a guest researcher, 客座). Unread captures that could only move a start year earlier are noted in each period's note (Fei Sun 2023-01, Barmpalias 2019-2020, Ji Qi/Yang Liu 2022).

## 2026-12-18 first-pass runner output (periods_school.py), reviewed by the coordinator

The runner (fetch, extract, gaps, deep) was stopped during `deep` on 2026-12-18 after 759 per-PI records had proved no year (the IIE roster holes need department sources, not per-PI pages).

- `faculty-periods.json`: eight no-listing-year PIs whose own pages state a dated CAS post. Each period was checked against its quote; four were corrected:
  - Jun Wan 2015 (Assistant Professor, NLPR, CASIA, 01/2015; D-0202(2)), Chenxi Wang 2022 (ICT), Ruqing Zhang 2022 (ICT), Wei Li 2023 (ICT), Chuan Zhou 2015 (IIE, then the Academy of Mathematics and Systems Science).
  - Yihong Wu: 2008 corrected to 2003 (Associate professor, Institute of Automation, Aug. 2003).
  - Zixuan Li: 2025 corrected to 2023 (Assistant Professor, ICT, 2023-2025; D-0202(2)).
  - Ernst Moritz Hahn: 2013-2017; the end comes from the same quote ("6/2013 - 10/2017: Research Associate Professor, ... Institute of Software").
- `gap-year-evidence.json` and `department-gap-years.json`: the gaps step tried the IIE supervisor and research-staff pages for 2019, 2020, 2022 and 2023 and proved nothing. The stored 2022-2023 captures of `xsjy2020/dsjs2020/` are page shells without the supervisor list, though the 2021, 2024 and 2025 captures of the same URL carry it. The 223 IIE holes stay open for a department-first round.

## Source ladder (D-0143, 2026-12-18): IIE department-first round 1 (CAS-S4IIE-1218)

IIE supervisor holes: 223 PIs, 655 gap-years (2019, 2020, 2022, 2023). Closed by dated department-level lists, cited per PI in `gap_year_evidence` (D-0149):

- 2019 and 2020: the IIE 导师介绍 articles under `yjsjy_101173/dsyd/`, which the first-pass `gaps` step never fetched (it read only the dsyd 2017 article and the shell index): "2019年招生导师列表" (`201807/t20180712_5041742.html`, memento 2019-07-16) and "2020年招生导师列表" (`201907/t20190722_5345078.html`, published 2019-07-22, memento 2020-05-22). The dsyd index itself is a 184-byte stub.
- 2022: the 2022-01-08 capture of `xsjy2020/dsjs2020/` carries the list only as an embedded image (`W020211231429471787077.png`, "2022年信息工程研究所招生导师列表", 187 rows read by eye, no Chinese OCR available). The 2022-06 to 2023-03 captures of the page have no list at all.
- Result: 486 of 655 gap-years closed, 59 PIs fully closed; gate 4 open items 224 to 165. Quotes in the 2022 items are transcribed from the image.
- Still open: 2023 for every PI (no 2023 supervisor list found: CDX of dsjs2020, zsxx2020, zxtz2020 and kybm2020/dsyjs2020 checked; the 2023-03 candidate was a retest-line notice), plus 4 PI-years in 2019, 6 in 2020 and 1 in 2022 whose name is not on that year's list.
- Not tried by this round: 2023 admissions catalogues (split to CAS-S4IIE-SRC-1218) and the 2021 image list (`W020201214543906988049.jpg`, memento 2021-01-02), which could close the 2020 stragglers.

### Coordinator review of the IIE round (2026-12-18, D-0205)

- 2019 and 2020 closures cite the IIE 导师介绍 articles "2019年招生导师列表" and "2020年招生导师列表" (Wayback mementos 2019-07-16 and 2020-05-22); every quote is verbatim in the stored text.
- 2022 closures cite the 2022 supervisor list, published only as an image. The coordinator read 90 of the 187 rows against the worker's transcription: the 79 non-guest rows matched, and one misreading was corrected (张棪, first read as 张岩, now closed for 2022).
- Guest supervisors (D-0205(2)): 33 PIs on the IIE roster carry 客座博导 or 客座硕导 rows; their gap years are closed like-for-like from the same lists. Whether a guest supervisor (several hold posts at other universities) is a CAS PI is a stage-3 basis question for the owner: 严寒冰 云晓春 刘吉强 包秀国 吴震 周渊 孙波 崔翔 张鸿 徐小琳 方滨兴 李瑞轩 林鹏 樊邦奎 汪立东 王丽宏 王勇 白硕 秦志光 程旭 舒敏 贺龙涛 贾焰 郭涛 金海 陈左宁 陈恭亮 陈训逊 韩臻 颜永红 高随祥 黄庆明 黄河燕.
- Still open: 2023 for every IIE PI (no list found yet; the admissions-catalogue search CAS-S4IIE-SRC-1218 is running), plus a few 2019, 2020 and 2022 stragglers. The 2021 image list (published 2020-12) has not been read yet.

## 2026-12-18 IIE round 2: doctoral admissions catalogues (D-0206)

IIE's own 博士招生专业目录 PDFs (2020-2023 editions, stored in schools/cas/raw/school-captures.sqlite, found and re-verified by CAS-S4IIE-SRC-1218, sources file scratch/s4-1217/cas-iie-sources-1218.json) were applied by the coordinator to every PI-year still open that a catalogue names: 71 PIs for 2023 (2023 edition) and 2 for 2020. Gate 4 open: 165 before, 93 after. Left: 86 PIs open for 2023 (mostly 硕导, master's supervisors, whom the doctoral catalogue does not list; IIE's 2022-2023 master's catalogues name no supervisors), plus 2019, 2020 and 2024 stragglers. The image-only 2019 edition (P020181212378490890638.pdf) and the 2021 supervisor-list image are stored but unread.

## 2026-12-18 IIE round 3 (CAS-S4IIE3-1218, D-0187): stragglers, 2023 own profiles, searched_no_source (D-0191)

Gate 4 open items 93 before, 19 after (18 PIs open for 2023, plus 丁世飞, who has no period and is not an IIE gap; 69 PIs closed as SEARCHED_NO_SOURCE, 7 PIs gained dated evidence this round).

- 2020, from the IIE supervisor-list image W020201214543906988049.jpg (page `xsjy2020/dsjs2020/`, memento 2021-01-02, sha256 2adc7030...; stamped 2020-12-14 in its file name and folder `/202012/`, no date printed in the picture, so the coordinator should confirm D-0206(2) applies): 陈克非 and 冯荣权 (教授 客座博导, room 1) and 姬东耀 (副研究员 硕导, room 3). The other three images of that page were not fetched. The whole image was read in 6 crops; every row is in scratch-cas/rows_2021_image.txt. 高随祥 is not on it.
- 2019: the image-only 2019 doctoral catalogue (notice 2018-12-12, sha256 ee8e6c3c...) was read page by page (scratch-cas/rows_2019_catalogue.txt). It names none of 陈克非, 冯荣权, 杨军 (杨健 appears, a different name).
- 2023, stored own-profile captures: 黄震宇 (UCAS profile 2023-12-06, 副研究员 2014-10~现在), 李永强 (2023-12-08, 硕导), 吕克伟 (2023-09-26, 硕导), 王平建 (2023-09-30, 硕导). The stored 2023 captures of the pages for 张闯 and 易小伟 are other people's profiles and were not used.
- 2023, per-PI searches: 35 open PIs have a UCAS profile URL in census-additions. Whole-window CDX (2016-2026) exists for 16 (cached by `deep` or run this round); none holds a 2023 capture beyond the four above. CDX for the other 19 (and the profile whose URL embeds a mailbox, not queried) was not obtained this round: the shared Wayback slot took about 10-25 minutes per query, so I stopped the batch. Those 18 PIs stay UNRESOLVED for 2023 (listed by the gate). The coordinator's dsjs2020/2022* and /2023* prefix CDX returned 0 captures.
- D-0191: for 69 PIs the year is marked searched_no_source with rounds 3 (2023 for 65 PIs; 2019 for 陈克非, 冯荣权, 杨军; 2020 for 高随祥; 2024 for 王鹏), each year's search logged in `gap_ladder`.

### Coordinator review of IIE round 3 (2026-12-18, D-0207)

Re-checked: the four 2023 own-profile captures (pieces joined by "; " are each verbatim; captures 2023-09 to 2023-12) and the three rows read from the 2021 supervisor-list image (陈克非 and 冯荣权 教授 客座博导, 姬东耀 副研究员 硕导), whose date is IIE's own upload stamp in the file URL (D-0207(1)). D-0191 marks: 69 PIs after three logged rounds (D-0207(2)). Left open: 18 PIs with an own UCAS profile URL whose CDX had not run (coordinator query running), and 丁世飞 (stage-3 basis question, D-0204).

### IIE round 4 and close (2026-12-18, D-0208)

- Coordinator whole-window Wayback CDX of the own UCAS profile URL for the 18 PIs still open for 2023 (刘延伟 刘超 刘银龙 吕红蕾 唐鼎 张妍 张棪 张顺亮 弭伟 徐艳云 李佟 李宏佳 李敏 李杨 李梅梅 王思叶 芦翔 韩春静): 2 to 12 captures each, none in 2023. Each is marked searched_no_source with rounds 4 (D-0191, D-0208(1)); the CDX result is logged in the PI's `gap_ladder` for 2023.
- 丁世飞: his only CAS post is 研究员客座研究员 (guest) at ICT, beside his own post at China University of Mining and Technology. Set is_pi false in census-additions.json (D-0196, D-0204(2), D-0208(2)).
- Gate 4: 19 open before, 0 after (contiguous listings 553, periods 92, searched_no_source 87).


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

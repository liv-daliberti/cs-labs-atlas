# Sun Yat-sen University (sysu): stage 4

## Periods for PIs with no listing year (D-0189, 2026-12-17)
Gate 4 listed 75 census additions as "no period, listing years []" (admitted on undated ORCID rows or an undated own page). Ten now have a reviewed period; 65 stay open.

| kind | PIs | start years |
|---|---|---|
| explicit_appointment_statement (own page) | Xiaoxi Zhang, Qianyi Huang, Yanlin Wang, Yongping Pan | 2020, 2022, 2022, 2019 |
| profile_career_span (own page, rank and years) | Jiachi Chen, Teng Huang, Lin Chen, 胡希平 | 2022, 2020, 2019, 2021 |
| earliest_dated_official_profile (lower bound) | 操晓春, 胡天江 (SYSU news 2024-09-27) | 2024, 2024 |

Ends: Jiachi Chen 2025, Teng Huang 2026, Yongping Pan 2024, Lin Chen 2025, 胡希平 2022 (dated moves, D-0148). The other five are open-ended.

Open (65): every other PI. The ORCID rows are not used (owner ruling pending). SYSU department hosts are Wayback-only (robots 403); the CDX for the cse roster returned nothing, the stored cse captures hold no PI names, and Chinese rosters cannot be tied to English census names without more identifiers. Each open PI has `why_no_period`.

Gate 4 on this worktree: open 75 -> 65.

## Round 3: periods from stored ORCID employment rows (D-0195, 2026-12-17)
Gate 4 open "no period, listing years []": 65 -> 17. 48 PIs now have a reviewed period (`s4_addperiods_20261217`), all `explicit_appointment_statement` from the PI's own employment row in the stored copy of their ORCID affiliationGroups.json (schools/sysu/raw/school-captures.sqlite, table live; nothing fetched). Each row names SYSU (or an SYSU hospital or cancer center), a faculty rank (D-0196) and a start year.

| start year | PIs |
|---|---|
| 1988-2009 | Guocan Feng, Huaijie Zhu, Xingcheng Liu, Hai Wan, Yang Yu, Jiangtao Ren, Wei Lu, Di Wu |
| 2010-2019 | 18 PIs (e.g. Li Chen 2010, Ming Li 2013, Liang Lin 2014, Haotian Lin 2016) |
| 2020-2025 | 22 PIs |

Ends (dated on the same record, D-0148): Ming Li 2018, Jun Li 2022, Zhichao Lu 2023, Shaolin Liao 2023. Wei Liu's row carries an end year of 2035; it is a planned term, not used, so the period is open. Rank rows that are not faculty (postdoc, instructor, research associate, visiting, adjunct) were skipped; the start is the earliest qualifying SYSU row.
Caveat: a row such as Professor from 1988 combines the entered employment start with the title as entered; the rank may be later than the start year. The start year is only a lower bound for admitting papers.

Open (17): seven PIs whose stored SYSU ORCID row has no start year (Qing Gao, Fangguo Zhang, Weigang Wu, Wuhui Chen, Zibin Zheng, wan Quan Liu, Zhuangbin Chen); ten whose stored own page states the rank only as current with no year and has no dated capture stored (Xianwei Zhang, Zhilin Zhao, Li Shen, Feng Gao, Shan Wang, Yongmei Liu, Yulan Guo, Chao Gou, Keze Wang, Eun-Young Kang). Each has its reasons in `why_no_period`.

## Research round for the 17 open no-period PIs (D-0189, D-0195, D-0199; 2026-12-17)
Gate 4 open "no period, listing years []": 17 -> 0 (sysu gate 4 passes). Reviewed `s4res_periods_20261217`. Nothing contacted but the kit (Wayback via the shared slot for CDX history and mementos); ORCID never.
- Rung 1 (own page says a year and a rank): Xianwei Zhang 2020 (own page memento 2020-10-26 "10/2020: Joined Sun Yat-sen University" with Associate Professor; the school's own cse.sysu.edu.cn teacher page, memento 2025-02-21, "副教授（2020-）" and "2020.10 - 今 中山大学 计算机学院 副教授"; round 3 had judged the 2026 copy undated and missed the "(2020 - )"); Eun-Young Kang 2014-2018 (own page: "starts working as an associate professor at Sun Yat-Sen University, May 16th 2014"; she is now at the University of Southern Denmark: last SYSU courses Fall 2018, first SDU courses Spring 2019, so the period ends at 2018 under D-0148; the page gives no exact departure date).
- Rung 2 (earliest dated archived copy of the PI's own page; CDX history tried for each page): Yongmei Liu 2015 (memento 2015-02-14, "currently a professor in the Department of Computer Science at Sun Yat-sen University"; the 2013 memento is a text-free frameset), Chao Gou 2020 (memento 2020-11-06, Assistant Professor), Keze Wang 2022 (mementos 2017 PhD student and 2021-01 UCLA postdoc show no SYSU post; 2022-01-19 Associate Professor), Shan Wang 2024 (memento 2024-07-20), Zhilin Zhao 2025 (memento 2025-05-22), Yulan Guo 2025 (mementos 2023-12-31 and 2024-04-19 name no SYSU post; 2025-01-04 "Professor, Sun Yat-sen University"), Feng Gao 2026 (the lab page is archived only from 2026-04-11; Professor of Medical AI at the Sixth Affiliated Hospital of SYSU). All lower bounds.
- D-0199 rung 3, `observed_current_statement`, start = capture year 2026, flagged: 7 PIs from their own stored ORCID employment row with no start date (read from the `affiliationGroups.json` copy fetched 2026-12-14): Qing Gao (Associate Professor), Fangguo Zhang, Weigang Wu, Wuhui Chen, Zibin Zheng (the Professor row, not Deputy Dean), wan Quan Liu (Professor, School of Intelligent Systems Engineering), Zhuangbin Chen (Assistant Professor); and Li Shen from his own homepage stored 2026-12-14 (its only memento, 2024-04-13, shows him at JD Explore Academy). Papers before 2026 are not admitted for these 8. For the ORCID rows the "same page's Wayback history" is not applicable (ORCID is never contacted); the official cse/sse teacher pages exist in Wayback only from 2025 (CDX of cse.sysu.edu.cn/teacher/ lists 33 pages, all 2025-2026, and only Xianwei Zhang of the 17 PIs is among them), and the census names are English-only, so no roster entry could be tied to the other six.

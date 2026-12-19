# Fudan: stage 4 (appointment periods)

## Source ladder, round 1 (D-0143, prep 2026-12-18, claude fudan-prep)

Gate 4 on the school: 49 open before (3 span gaps, 46 PIs with no listing year); 25 open after this round (24 closed, 0 D-0191 marks).
This is round 1 for every Fudan year: no D-0191 mark is written. Closures are keyed by the exact gate name and the collection_person_id
(held in the entry); the census may change before landing.

### Sources used (all Fudan-hosted or the PI's own page; all stored in schools/fudan/raw or listings/raw)
- CS roster captures already in the stores (page_id=351 2016/2018/2019 bilingual rows "张奇/Qi Zhang", cat=132 2016-2020, 24826/list.htm 2021-2025,
  teacherHome feed 2025-08-31, rendered zzjs_39692 list 2026-12-10). 8 of the 46 additions are the same person as a Chinese-named census row on
  those lists (张奇, 张源, 徐扬, 杨广亮, 李直旭, 马兴军, 曹艺馨, plus 柴洪峰/刘森/高跃 held back, see questions). Their roster years are cited per year.
- Own career spans with rank (D-0151, kind profile_career_span): 张源 (Assistant Professor 2014.07, Associate 2017.12, Professor 2022.12; github page),
  李直旭 (准聘教授 CS 2021-至今, kw.fudan.edu.cn), 曹艺馨 (tenure-track Professor CS 2024.07-now), 陈涛 (SIST en-fit page: Young Researcher 2019.03,
  Professor 2023.12), 刘海涛 (faculty.fudan.edu.cn: 文科资深教授 2024.12-Now), 王烁 (basicmed: 青年研究员 2021.03-至今), 徐佳伟 (icmne list: 研究员 2018-至今),
  李炎 (icmne list: 青年研究员 2024.09-至今).
- Dated department lists (kind dept_listing): icmne.fudan.edu.cn 教师名录 entries dated 2025.05.22 (江文宁, 徐佳伟, 李炎; observed 2025-05-22 for 2025, the 2026 fetch for 2026),
  fit.fudan.edu.cn 教师名录(按职称) 2026-12-11 (陈涛 正高; 王昕, 高跃 特聘教授), spacenet.fudan.edu.cn people page (陈哲).
- 2026 own or unit profile pages (profile_capture): fdsm.fudan.edu.cn faculty profiles (窦一凡 教授, 胡建强 弘毅讲席教授, 周明龙 副教授), faculty.fudan.edu.cn (康晓洋 副研究员),
  own sites (陈迟晓, 田春旭, 李骏, 毕朝日).

### Closures by year
| PI (gate name) | period start | years proven | main kinds |
|---|---|---|---|
| Qi Zhang | 2016 | 2016-2026 | roster rows + own page |
| Yuan Zhang | 2016 | 2016-2026 | roster rows + career span |
| Yang Xu | 2019 | 2019-2026 | roster rows (names only) + own page |
| Guangliang Yang | 2021 | 2021-2026 | roster rows + own page |
| Zhixu Li | 2021 | 2021-2026 | roster rows 2021-2024 + career span |
| Xingjun Ma | 2022 | 2022-2026 | roster rows 2022-2025 + own page |
| Yixin Cao | 2024 | 2024-2026 | roster rows + career span |
| Tao Chen | 2019 | 2019-2026 | career span + unit list |
| Jiawei Xu | 2018 | 2018-2026 | career span on unit list |
| Shuo Wang | 2021 | 2021-2026 | career span on unit page |
| Haitao Liu | 2024 | 2024-2026 | career span on faculty page |
| Yan Li | 2024 | 2024-2026 | career span on unit list |
| wenning jiang | 2025 | 2025-2026 | dated unit list |
| Zhe Chen, Xiaoyang Kang, Chixiao Chen, Chunxu Tian, Jun Li, Zhaori Bi, Yifan Dou, Jian-Qiang Hu, Minglong Zhou, Xin Wang, Yue Gao | 2026 | 2026 | 2026 unit or own page |

Every period start is a lower bound (first year a cited source proves); no end is claimed. The ORCID-derived start dates (2018-2025 for most of these) are NOT cited anywhere; the 2026-only
periods therefore bound the papers to 2026 until a round-2 source (Wayback copies of the same unit pages and profile URLs) proves earlier years.

### Still open after round 1 (25), none marked D-0191
- 董启文, 韩绛青, 朱洁 (2017): the four 2017 cat=132 captures and the 2018 ones never carry the names; they appear only on page_id=351 (2016, 2018, 2019), which has no 2017 capture.
  Round 2: Wayback CDX for their person pages (census profile_url page_id=1811 for 董启文) and the 2017 staff pages; the Software School is an unchecked hypothesis.
  The shared Wayback slot did not answer within 10 minutes in this round (two CDX requests), so no Wayback result is cited.
- 22 ORCID-derived additions with no Fudan-host page in the stores; per-PI search logs and the candidate unit page for round 2 are in each entry's gap_ladder.
  Candidates seen but not used: 王峰 (Feng Wang, rank conflict), 邱堃 (Kun Qiu, listed under 初中级), 柴洪峰 (Hongfeng Chai, academician), 刘森 (Sen Liu, CS name-only).
- L. Jeff Hong is absent from the School of Management directory of 2026-12-18 (faculty-directory); if a departure date is found, D-0148 closes the period at the last proven year.

### Owner questions
1. 8 additions duplicate Chinese-named census rows (张奇, 张源, 徐扬, 杨广亮, 李直旭, 马兴军, 曹艺馨, probably 柴洪峰): merge them at stage 2 (native_pi_merges) so the listing years carry, or keep the periods? Recommend the merge (stage 2 field; not touched here).
2. Names-only roster years (no rank on the page) closed with a rank proven only in 2026 or by an own career span: accept as D-0151 style evidence? Recommend yes, as the census already counts these years as listed.
3. 张源: his own page gives Assistant Professor 2014.07-2017.11 and Associate Professor 2017.12-2022.11, but the 2016/2018/2019 roster pages print 讲师/Lecturer. Recommend the span (讲师 is commonly rendered assistant professor).
4. 徐扬 vs 许扬 (both pinyin "Yang Xu", both on the CS roster): name-only link; recommend a person-page check in round 2 before relying on years before 2026.
5. Out of computing scope on their face (is_pi / stage-2 untouched): 嫣 李 (Medicinal Chemistry), Yun Liu (Biochemistry and Molecular Biology), Li Jin (Life Sciences), Ying Mao (Huashan neurosurgery), Feng Zhang (Atmospheric and Oceanic Sciences), Wang, Lin (Social Work), Yude Bi (Foreign Languages), Haitao Liu (linguistics, closed here), Shuo Wang (basic medicine, closed here). Recommend the scope owner review before round 2 spends effort.

Coordinator review (claude-s4-1217, 12-18): 83/83 evidence items re-verified against the fudan stores, including the js_render DOM of cs.fudan.edu.cn/zzjs_39692 (dom sha 4473ea12…, the recorded live-listing source). The four roster quotes were rewritten in page order, rank heading first ("教授 [...] 张奇", "教授 [...] 张源", "教授 [...] 徐扬", "青年副研究员 杨广亮"), and the Yuan Zhang homepage quote was re-taken verbatim. The same roster prints 徐扬 under 教授 and 许扬 under 青年研究员, so they are two people, and the professor "Yang Xu" homepage is 徐扬.

## Source ladder, round 2 (D-0143, prep 2026-12-18, claude fudan-prep)

Gate 4 on the copy: 25 open before round 2, 13 open after (9 periods and 3 D-0191 marks added; 0 existing periods touched). Evidence re-check: 105/105 items (sha256 in the fudan stores, quotes verbatim).
Wayback: the shared slot was asked once more early (CDX of www.cs.fudan.edu.cn/?page_id=1811); no answer in 11 minutes, the request was stopped by its PID. Everything below is live-only.

### Closures by source
| PI (gate name) | start | years | source |
|---|---|---|---|
| Yiqun Dong | 2019 | 2019-2026 | own page career span "2019年12月-今 青年研究员" (aero-mech.fudan.edu.cn, page dated 2021-07-06) + dept 副教授 list |
| Haozhe Zhu | 2025 | 2025-2026 | fics.fudan.edu.cn profile "2025年5月至今担任青年研究员" + unit 青年研究员 list |
| Sen Liu | 2023 | 2023-2026 | fintech.fudan.edu.cn faculty page 2023-06-29; CS news 2024-06-16; institute news 2025-06-25; 2026 list. Same person as census row 刘森: stage-2 merge |
| Hongfeng Chai | 2021 | 2021-2026 | CS roster rows 柴洪峰 2021-2026 (name-only, D-0203) + 教授 on the institute page of 2023-06-29. Census row 柴洪峰: stage-2 merge |
| Xiao-Yong Zhang | 2026 | 2026 | istbi.fudan.edu.cn 青年研究员 list + own unit page (张孝勇) |
| Wen-Ming Chen | 2026 | 2026 | bme-faet.fudan.edu.cn own unit page 青年研究员 (unit differs from the ORCID hint) |
| Feng Wang | 2026 | 2026 | fit.fudan.edu.cn EM-wave lab list (副教授) + lab page (青年副研究员) |
| Bin Shi | 2026 | 2026 | own page, Associate Professor with tenure, CMIS Fudan |
| xinhua zeng | 2026 | 2026 | yw.fudan.edu.cn team page (双聘研究员; published 2024-05-17, 2026 is the capture year, D-0199) |

### D-0191 marks (rounds 2, year 2017)
董启文, 韩绛青, 朱洁. Round 1 logged the stored 2017 rosters; round 2 logged the Wayback CDX stop, the live person pages (page_id 1811/1832/2073 now serve the college home page, sha e20256f8),
the script-built 软件学院 list and a dated-news search. No 2017 source exists in the stores. Papers of 2017 are not admitted for these three.

### Still open (13)
- Not found: Jian Xu, Yu Wang, Guo-Niu Zhu (units are in the script-built ciram.fudan.edu.cn list, siteId 1083; a js_render capture on a compute node was not run), Wei Li (faet.fudan.edu.cn does not resolve from here), L. Jeff Hong (no departure statement), Kun Qiu (助理研究员, see question 2).
- Group C, not worked (7): 嫣 李, Yun Liu, Li Jin, Ying Mao, Feng Zhang, Wang Lin, Yude Bi.

### Owner questions (round 2)
1. 董启文: his ECNU page (dase.ecnu.edu.cn) says "2010年出站后留校任教 ... 2016年起任职于华东师范大学", yet page_id=351 lists him in 2018 and 2019. The two years look stale. Recommend keeping the 2017 mark and treating 2018-2019 as listing-only; or end the period at 2016 (D-0148 forbids shortening against a later dated listing).
2. 邱堃 (Kun Qiu): the post is 助理研究员 (entry research grade), join date 2023-09-14. Recommend not counting it (stage-3 basis question) unless the owner accepts CAS-style 助理研究员 as ladder (D-0202(2)).
3. Feng Wang: ranks differ across pages (副教授 vs 青年副研究员; ORCID Professor 2025-12). Closed on the ladder grades shown; recommend accepting.
4. Wen-Ming Chen: the unit page names the engineering institute, not the Trustworthy Embodied AI institute. Recommend accepting (same name, same field, one Fudan unit).
5. Hongfeng Chai (academician, institute head, 教授 on the unit page): recommend counting him as a PI.
6. Merge at stage 2: 刘森 and 柴洪峰 census rows with the Sen Liu and Hongfeng Chai additions. Group C scope question from round 1 stands.

### Round 3 (coordinator, 2026-12-18)
A js_render capture of the College of Intelligent Robotics and Advanced Manufacturing faculty list (https://ciram.fudan.edu.cn/cslm/list.htm, DOM sha256 5af08e24219b…, Slurm 33007776 via tools/js_render_capture.py) closes 2026 for three PIs:
- Jian Xu = 徐鉴, 特聘教授, 智能机器人研究院
- Guo-Niu Zhu = 朱国牛, 青年副研究员, 智能机器人研究院
- Yu Wang = 王瑜, 青年副研究员, 光源与照明工程系. Identity rests on the name plus the college only; flagged for the owner.

Open after round 3 (10):
- Kun Qiu (助理研究员; ladder basis question).
- L. Jeff Hong (absent from the 2026 directory; earlier years need Wayback).
- Wei Li (faet.fudan.edu.cn does not resolve).
- 7 rows that look outside computing (嫣 李, Yun Liu, Li Jin, Ying Mao, Feng Zhang, Wang, Lin, Yude Bi), waiting on an owner scope ruling.

### D-0215 exclusions (coordinator, 2026-12-19)
The census-overrides file excludes eight people (`is_pi: false`, `exclude: true`), with the reason in each entry:
- `no_computing_basis` (7): 嫣 李, Yun Liu, Li Jin, Ying Mao, Feng Zhang, Wang, Lin, Yude Bi.
- `research_grade_not_ladder` (1): Kun Qiu.

The build (pihier/census.py) and stage_gate.pis_of honour these exclusions. census_build.py and home_departments_school.py do not. Before fudan's stage 3 runs home_departments_school, add the same eight to the fudan charter's [census].not_pi and re-run census_build, so they never enter the homes audit population. This is the UBC Hyeju Jang precedent, reported by claude-s3-1216 on 2026-12-19. As of 2026-12-19, fudan has no home-departments-school.json.

### Round 3, last two PIs (claude-easy3-papers-1219, 2026-12-19)
Both questions left open above are closed; gate 4 has 0 open.
- **L. Jeff Hong (洪流): 2018-2024.** The School of Data Science faculty list (sds.fudan.edu.cn/17428/list.htm) names him in dated captures from 2021-03-02 to 2024-07-09, and its text says he joined Fudan in 2018. The 2024-12-17 capture no longer names him.
- **Wei Li (李伟): 2018 onward.** His own profile at the Academy for Engineering and Technology (Wayback 2022-01-16 and 2023-09-26) says "2018年10月-至今 … 青年研究员". He is not the CS roster's 李伟.

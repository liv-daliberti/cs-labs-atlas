# ZJU stage 4

## Source ladder (D-0143, 2026-12-11)
Gate 4 before: 4 UNRESOLVED PIs (14 PI-years). After: 2 UNRESOLVED PIs; 5 PI-years now have dated sources, 7 stay open.

The gaps are per-person: each PI is listed by one college roster in some years, and the roster is missing from the archive in the gap years. Ladder used: step 1 (the PI's own person.zju.edu.cn card, other captures) and step 2 (the ISEE college list).

Closed with reviewed periods:
- 田翔 2025: own card person.zju.edu.cn/tianx, capture 2025-04-23, sha256 aa9cbb026e31b114a530d270e7ccbdab14b4dcd9df4dc914b6890c785c692808, "教授 | 博士生导师 单位 生物医学工程与仪器科学学院".
- 陈杭 2024, 2025: own card person.zju.edu.cn/0094106, captures 2024-07-26 (sha256 2d5151e8...) and 2025-04-23 (sha256 d7f3fdd6...), same wording.

Still UNRESOLVED (dated sources found for some years, but a partial period would hide the open years, so the gate still lists them):
- 金韬 2020, 2021 open; 2022 and 2023 have dated ISEE list captures (www.isee.zju.edu.cn/szjs2/list.htm, 2022-08-14 and 2023-04-01) that list 金韬 教授 in the page HTML; the stored text extraction misses the names (block extractor drops them). The ISEE list has no capture before 2022-08; his card is first captured 2022-10-06.
- 罗浩 2019, 2020, 2022 open; 2021, 2023, 2024, 2025 have dated own-card captures (person.zju.edu.cn/luohao, sha256 prefixes 000878a4, 7dabb8c4, 3406ac54, 72eb00ae). No card capture in 2019-2020 or 2022; the AERO roster URL is not in the stored sources.

Not tried: an AERO college roster (URL unknown), mypage.zju.edu.cn/luohao (probe stopped).

## Source ladder, leftovers round (D-0143/D-0149, 2026-12-11, task ZJU-S4L3-1211)
Gate 4 before: 金韬 [2020-2023], 罗浩 [2019-2025]. After: 金韬 [2020, 2021], 罗浩 [2019, 2020, 2022]. No gap was accepted.
- The years the first pass had proven only in `gap_ladder` text are now `gap_year_evidence` items (D-0149): 金韬 2022 and 2023 (ISEE 师资介绍 list captures 2022-08-14 and 2023-04-01, "金韬 教授"); 罗浩 2021, 2023, 2024, 2025 (own card captures, "副教授 ... 航空航天学院").
- New searches: CDX prefix person.zju.edu.cn/luohao 2019-2022 (only 2021-12-07; the other hits are a different person, luohaoze); mypage.zju.edu.cn/0096016 2019-2022 and person.zju.edu.cn/0096016 2019-2021: 0 captures. The stored cards carry no dated career span with rank (D-0151).
- Still open: 金韬 2020-2021 (no ISEE list or card capture before 2022); 罗浩 2019, 2020, 2022 (no card capture; no AERO roster stored). A dated 2019-2022 AERO or ISEE roster, or a career-span profile, would close them.

## Searched-no-source sweep (D-0191, 2026-12-17)
Gate 4 before: 金韬 [2020, 2021], 罗浩 [2019, 2020, 2022]. After: pass (2 PIs marked `searched_no_source`, 3 rounds each).
- Round 3 for 金韬: ISEE 师资介绍 list (21034 era). The 2020 captures are page shells without names; the 2021 captures (2021-09-18, 10-23, 11-30) hold page 1 of 20 only (names, no ranks) and he is not on it; CDX shows pages 2-20 were not archived in 2020-2021. The 21037 and 21080-21085 unit pages are the login page.
- Round 3 for 罗浩: the AERO college site is saa.zju.edu.cn; its roster pages are first archived 2023-03 (CDX 2018-2023), so no college roster exists for 2019, 2020 or 2022. His own card is captured only 2021-12-07 and 2023-01-28 in that span.
- Marked, not closed: 金韬 2020, 2021; 罗浩 2019, 2020, 2022.

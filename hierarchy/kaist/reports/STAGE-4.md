# KAIST stage 4: appointment periods and gap years

## Source ladder (D-0143, D-0148, D-0149, 2026-12-11)

Gate 4 before: 27 UNRESOLVED PIs, 105 PI-years. After (gate on this branch, no D-0149 subtraction yet): 16 PIs listed (11 closed); 12 of the 16 have some years proved in `gap_year_evidence` (the PIs and years still open are listed below). Every sha256 cited was re-checked against `schools/kaist/raw/school-captures.sqlite` (table captures).

Root cause of most gaps: the EE unit list (`ee.kaist.ac.kr/professor-s1/`) was read by the census only in its English form and only for the years where the English list was parsed. The stored Korean captures of 2022-2025 (and the 2025 all-pages captures `?page=2`, `?page=3` of 2025-12-05, plus 2025-05-13 and 2025-10-18) name each professor as "<Korean name> 직위 교수 ..." and were never read as listings. Step 2 (other unit lists): the Graduate School of Information Security list (`gsis.kaist.ac.kr/people/faculty`, "김용대 교수 전기및전자공학부", "유창동 교수 전기및전자공학부") and the BioEng list (`bioeng.kaist.ac.kr/index.php?mid=bio_03_01&category=8951`, 2023-05-21 and 8952 of 2025-05-15) supply the other years. The 2022-2024 EE captures hold the first page of the paginated list only; CDX for `?page=N` in 2022-2024 is empty (stored cdx table), so for PIs not on page 1 those years stay open.

Added after CDX showed two more URL eras of the EE list (step 1): `professor-s1/?index=<Korean initial>` (filter by initial) and `professor-s1/N/` (path pages). 23 captures were fetched through the kit (real memento datetimes in the stored URL): index lists ㅁ ㄱ ㅇ ㅅ ㅈ ㅂ for 2022-2024 and unfiltered pages 2, 3, 4, 9, 18 of 2024. They hold page 1 of each filter only, so names beyond the first page stay open.

### Closed (period entry `override_period_ladder_kaist_*`, start = first listing year, no end)
Joonhyuk Kang, Munchurl Kim, Kyeongha Kwon, Dae-Shik Kim, Yongdae Kim (2022-2025; EE Korean list; Yongdae Kim 2023-2024 via the gsis list "김용대 교수 전기및전자공학부"), Minsoo Rhu, Changho Suh, Myoungsoo Jung, Wanyeong Jung (2022-2025, EE index lists + 2025 pages), Min Jun Kim (2022-2025), 정재웅 (2022-2024: own EE profile page `ee.kaist.ac.kr/professor/15548/`, D-0148 own page, breadcrumb 홈 > 구성원 > 교수, no rank word on the page).

### Partly proved (`gap_year_evidence`; unproven_years keeps the full gap list so the gate holds them until D-0149 lands)
Hyun Myung, Jaekyun Moon (2022-2025; 2020, 2021 open); Seong-Ook Park (2022-2025; 2020, 2021 open); Changick Kim, Hoon Kim (2024, 2025; 2022, 2023 open); Chang D. Yoo (2020-2023, 2025; 2024 open); Hye Won Chung (2022, 2023, 2025; 2024 open); June-Koo Kevin Rhee (2025; 2020-2024 open); Chul Kim, Kwang-Hyun Cho, Dongsup Kim, Doheon Lee (2023 via BioEng list 2023-05-21; 2021 open: CDX has no 2021 capture of that list); 이상완 (2024 own page, 2025 BioEng 8952 list; 2021 open).

### Not found in any stored capture
Jeongseok Ha 2022-2025, Song Min Kim 2022-2025, Kyung Ryul Park 2025 (stored STP list is 2024-07-15 only).

### Notes
- The gsis list also names a different 정재웅 (computer architecture, 겸직교수 전산학부); not used.
- Remaining ideas: `professor-s1/N/` pages of 2022 and 2023 (CDX lists /2/ 2022-05-23, 2023-11-29, /3/ 2022-05-25 and others), ㅇ/ㄱ lists page 2 are not archived; professor_s2 pages of 2020-2021 for Myung, Moon, Park, Rhee.

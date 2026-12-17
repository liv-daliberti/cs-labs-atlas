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

## Source ladder round 2 (D-0143, D-0149, D-0151, 2026-12-11)

Gate 4 on this branch: 16 open PIs before, 10 after (6 closed). Every sha256 cited was re-checked against `schools/kaist/raw/school-captures.sqlite` (table captures). New captures were fetched through the kit, one request at a time (about 6 minutes each).

Found: the EE site gave each professor an own page `ee.kaist.ac.kr/professor/<id>/` (Korean) and `/en/professor/<id>/` in 2022; the ids were read from the stored list captures' links. The page sits under the department's 홈 > 구성원 > 교수 breadcrumb (English: People & Life > Faculty), so it counts as a dated own page (round-1 ruling for 정재웅). EE school news items carry a printed date and a professor title (D-0151).

### Closed (period entries `override_period_ladder_kaist_*`, start 2019 = first listing year, no end)
- Changick Kim: own pages 12156 (2022-09-27, 2023-12-11) plus round-1 list items 2024, 2025.
- Hoon Kim: own page 12356 (2022-10-04); EE news "supervised by Professor Hoon Kim", dated 2023.01.04 (2023).
- Song Min Kim: own page 16205 (2022-05-25); EE news dated 2023.08.09, 2024.06.14 and 2025.05.09, each naming Professor Song Min Kim.
- Chang D. Yoo: 2024 by EE news "EE Professor Yoo Chang-Dong's Lab Wins 1st Place ..." dated 2024.10.30 (other years from round 1).
- Hye Won Chung: 2024 by own page `/en/professor/chung-hye-won/` (2024-10-12).
- Jeongseok Ha: 2022 own page 12299 (2022-09-27); 2023 and 2024 by the Korean list filtered by initial ㅎ ("하정석 직위 교수", 2023-12-09 and 2024-09-19); 2025 own page 12299 (2025-05-13).

### Partly proved
- June-Koo Kevin Rhee: 2022-2025 proved (own page 12256 captures 2022-06-25, 2023-09-21, 2024-06-21; 2025 list from round 1). 2020, 2021 open.

### Still open (UNRESOLVED), with what failed
- Hyun Myung, Jaekyun Moon, Seong-Ook Park, Rhee, 2020-2021: stored professor_s2 pages of 2020-2021 are pages 1-4 and 9; pages 5-8 (where they sat in 2019) have no archived 200 capture (CDX exact queries for 2020 and 2021 are empty); the `professor?page=` lists of 2021 are pages 1-4 and 15; the per-person page URL era (`/professor/<id>/`) starts in 2022 (CDX for the Moon page id 12180 in 2020-2021 is empty). EE news in the host CDX list holds no 2020-2021 item naming them.
- BioEng group for 2021 (Chul Kim, Kwang-Hyun Cho, Dongsup Kim, Doheon Lee, 이상완): no archived 2021 capture of the BioEng faculty lists (round 1 CDX); not retried.
- Kyung Ryul Park 2025: no STP faculty capture in 2025 (host CDX of stp.kaist.ac.kr lists FacultyFull_time_Professor only on 2024-07-15, and /view/id/11 has no 2025-2026 capture). His lab homepage `di-lab.kaist.ac.kr` was captured on 2025-07-03 but names no rank for him (only a "Professor" contact label), so it proves nothing.

## Searched-no-source sweep (D-0191, 2026-12-17)

Gate 4 before: 10 open PIs. After (this branch): 0 open; 8 PIs carry `searched_no_source`, 2 closed with a source.

Closed in an extra round (BioEng 2021, one round had searched it before). The stored 2021 captures of the BioEng homepage carry dated news items: Kwang-Hyun Cho 2021 (capture 2021-03-08, item dated 2021-01-13 "조광현 교수 연구팀 ...", D-0151) and Chul Kim 2021 (capture 2021-04-17, item dated 2021-03-09 naming 지도교수 김철; the title is the Korean word for advising professor, owner may want to confirm it counts).

Marked searched-no-source (2 rounds each, source kinds logged in `gap_ladder`):
- Hyun Myung, Jaekyun Moon, Seong-Ook Park, June-Koo Kevin Rhee, 2020 and 2021: EE list pages 5-8 are not archived in 2020-2021; per-person page era starts 2022; no EE news item (rounds 1 and 2).
- Dongsup Kim, Doheon Lee, 이상완, 2021: no archived BioEng faculty list in 2021 (CDX empty; prefix CDX for `index.php?mid=bio_03` 2020-2022 lists only bio_03_02 and bio_03_03); homepage captures of 2021 name none of them (round 1 and this round).
- Kyung Ryul Park, 2025: no archived STP faculty page in 2025 (rounds 1 and 2).
Papers of these PI-years are not admitted (D-0191).

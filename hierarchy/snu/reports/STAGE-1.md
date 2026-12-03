# Seoul National University stage 1 (2026-12-03): gate PASS

Departments: CSE (Dept. of Computer Science and Engineering), ECE (Dept. of Electrical and Computer Engineering), GSDS (Graduate School of
Data Science, opened 2019), AIP (Graduate School of AI / AI Institute). Formats in `tools/listing_formats.py` with fixture tests
`tests/test_snu_listing_formats.py`: `snu_cse_any` (Drupal and Next.js eras), `snu_ece_any` (ee.snu.ac.kr dl list 2016-2023, ece.snu.ac.kr
2024-), `snu_gsds_any` (Drupal-era /ko/faculty and /people/faculty/), `snu_gsai_cards`.

URL eras (exact-URL CDX, 200 captures):
- CSE: cse.snu.ac.kr/en/people/faculty 2016-2026 (none in 2018); Korean cse.snu.ac.kr/people/faculty for 2019H1; emeritus list 2016-2026.
- ECE: ee.snu.ac.kr/faculty/professor and /emeritus-professor 2016-2023 (wayback-only: the live ee host times out); ece.snu.ac.kr
  research-faculty/faculty/full-time and /emeritus 2024-.
- GSDS: gsds.snu.ac.kr/ko/faculty 2020-2021H1; /people/faculty/ 2023-.
- AIP: gsai.snu.ac.kr faculty list (교수진 목록) 2022H2-.
Jobs: discovery 32697585, 32698080, 32698828, 32699329; DBLP 32697577; snapshot-ext 32697571/32697864; captures 32701349-32701356 and
32702751-32702758 (resumable 59-min afterany chain). `plan_fetch.py snu --check`: 0 unplanned.
`listing_rows.py snu`: 3,718 rows; people CSE 121, ECE 261, GSDS 68, AIP 104.
`atlas stage-gate snu 1`: PASS, 4 departments, 0 open, 12 reviewed gap years.

Open years (recorded as `listing_gaps` with the search; not waived): CSE 2018; GSDS 2016-2019 (school opened 2019; no 2019H2 capture) and 2022;
AIP 2016-2021 (site first archived 2020-06; 2020-2021 captures hold no faculty list). GSDS/AIP pre-founding years close only with an
owner-reviewed `founded_year`.

Scope (coordinator, under D-0099): the Advanced Institute of Convergence Technology (Suwon, I4210120602) is related, regex-only; SNU Hospital,
Bundang and the other hospital units are `openalex_related` (their lineage holds the SNU parent id, so excluding them would strip SNU works).

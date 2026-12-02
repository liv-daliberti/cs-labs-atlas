# Nanjing University stage 1 (2026-12-02): gate PASS

Departments (all coverage full): CS (School of Computer Science and Technology), AI (School of Artificial Intelligence), SE (Software Institute),
IS (School of Intelligence Science and Technology, Suzhou campus; in scope by D-0103). ISE and ESE are affiliated units (discovery).
Formats in `tools/listing_formats.py` with fixture tests `tests/test_nju_stage1_listing.py`: `nju_webplus_lists` (CS, AI WebPlus column lists),
`nju_software_szdw` (SE 2020-), `nju_software_joomla_faculty` (SE Joomla 2016-2019), `nju_is_teacher_json` (IS teacher service; adapter in
`listings/scripts/json_people.py`).

URL eras (exact-URL CDX, 200 captures):
- CS: cs.nju.edu.cn/1651/list.htm (all ranks) 2016-2026; the rank lists 2639/2640/2641 are planned only for the 1651 page's gap half-years (2017, 2021H1).
- AI: ai.nju.edu.cn/people/list.htm 2019H1-2026H2 (nothing earlier).
- SE: Joomla article id=8 2016H2; index.php/filing-materials/8 2018H2-2019H2; szll/szdw/index.html 2020H1, 2022, 2024-2026.
- IS: is.nju.edu.cn/57159/list.htm 2024H1-2026H2, but the list is filled by script from `_wp3services/generalQuery` (no archived capture): every
  archived capture parses 0 names. The roster comes from the reviewed live supplement `hierarchy/nju/reviewed/live-listing-sources.json`
  (one saved service response, 2026-12-02, 82 people).
Jobs: discovery and DBLP 32691333; captures 32693883, 32693996, 32693998, 32694000, 32694002, 32694004, 32694006 (resumable 59-min chain).
`listing_rows.py`: 5,461 rows (82 of them live); people per department CS 317, AI 54, SE 86, IS 82.
`atlas stage-gate nju 1`: PASS, 4 departments, 0 open, 16 reviewed gap years.

Open years (recorded as `listing_gaps` with the search; not waived):
- AI 2016, 2017, 2018: no capture of the people list before 2019H1. Whether the school existed before 2018 is an owner question (`founded_year`
  needs owner-reviewed history evidence; none is stored yet).
- SE 2017, 2021, 2023: no capture of the era's URL in those years.
- IS 2016-2025: no capture before 2024H1; the 2024-2025 captures hold no names (script-rendered). Same `founded_year` question (Suzhou campus school).

Coordinator decision for owner review: the IS service reports total=90 but delivers 82. In 30-row pages it returns 29, 24, 29 and then nothing,
so the 8 records are withheld inside the pages after counting (server-side), not lost by our paging; the public page renders the same 82. The live
supplement is marked complete at 82 on that basis. If the owner prefers to keep it incomplete, IS has no roster source and stage 1 reopens.

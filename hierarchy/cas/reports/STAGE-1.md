# CAS stage 1: NOT PASSED (2026-12-02, claude-cas-onboard-1202). Stopped after discovery, two formats and the charter eras.

Captures were not started (`run_school.sh cas` would store every ICT/IIE/UCAS capture as `unusable`: no formats yet for those eras).

Why it stopped: the shared Wayback slot (6 s per request, ~10-20 processes queued) delivered about one CDX answer per 4-6 min and one sample capture per ~10 min,
with intermittent `Connection refused`. Discovery of the 25+ URLs took ~3 h; the capture run needs ~250 slot captures plus pager pages.

## URL eras (exact-URL CDX, 2026-12-02; all in schools/cas.toml)
| dept | slot | URL | archived half-years |
|---|---|---|---|
| ICT | researchers / associate | www.ict.cas.cn/rcjy/zgjgwry/, fgjgwry/ | 2016H1-2020H2 (43 / 39 captures) |
| ICT | researchers / associate | www.ict.cas.cn/yjdw/yjy2020/, fyjy2020/ | 2020H2-2026H2 (28 / 31) |
| ISCAS | researchers / associate | www.is.cas.cn/rcdw2016/yjyzgjgcs2016/, fyjygjgcs2016/ | 2016H2-2026H1, 2022H2 missing (50 / 55) |
| ISCAS | new site | www.is.cas.cn/rcdw/yjy/, fyjy/ | 2026-08 only (1 capture each) |
| CASIA | researchers / associate | www.ia.cas.cn/rcjy/zgjgwry/, fgjgwry/ | 2016H1-2024H1 / -2023H1 (53 each) |
| CASIA | new site | www.ia.cas.cn/rcdw/yjy/, fyjy/ | 2024H2-2026 (13 / 14) |
| IIE | candidates | www.iie.cas.cn/yjdw2020/zgjkygw/, fgjkygw2020/ ; www.iie.ac.cn/jggk_101117/zzjg/kybm/dwyjs/ | 2021-2026 (15 each); 2016-2020 (20) |
| UCAS CS | professors / associate | scce.ucas.ac.cn/index.php/zh-CN/people/professors, associate-professors | 2022H2-2026 only (6 each); lecturers query refused, not answered |
Dead ends: www.ict.ac.cn/yjdw/yjy2020/ only from 2024; www.ict.ac.cn/jssgk/jssdw/ is the "about" page, not a roster; iscas.ac.cn/rcdw/yjy/ never archived; iie.cas.cn/xsjy/yjsdsjs/ no 200 capture.

## Formats (tools/listing_formats.py, tests/test_cas_listing_formats.py, commits c34368319, b7e28b73f; each checked on a real capture)
- `cas_thumbs` CASIA 2016-2024 (12 names per page, 9 pages in 2018); `cas_name_cards` CASIA 2024-2026 (20 per page, data-pagecount 7).
- `cas_ict_table` ICT 2016-2020 (25 per page, 3 pages); `cas_ict_avatars` ICT 2020-2026 (24 per page, 4 pages).
- `cas_text_names` ISCAS 2016-2026 (78 researchers in 2018, free-text names).
- TRS pager (`共N页` or data-pagecount, index_N.html) added to is_paged / page_links.
- ISCAS new site: is.cas.cn/rcdw/yjy/ 2026-08-05 is a 318-byte JS redirect stub to a dated article, so the new-site slots were removed and 2026H2 is recorded as an open gap.

## Capture chain (2026-12-02, resumable, shared queue)
Jobs 32694496 -> 32694497 -> ... -> 32694503 (8 x 59 min, `--dependency=afterany`), script scratch/onboard-1202/cas-captures.sbatch (`run_school.sh cas 8`). IIE and UCAS CS slots have no format yet: their captures will be stored `unusable` (replan with `listings/scripts/replan.py cas <slot>` after the formats).

## Session 2 (2026-12-02, claude-cas-onboard-1202): formats for every era, IIE and UCAS findings, chain 2

New formats (tools/listing_formats.py, tests/test_cas_listing_formats.py, each from a stored capture):
- `cas_td_names` (ISCAS 2023-24: Excel-pasted table, one name per td) and `cas_sourcedb_cards` (CASIA 2016: photo-and-name table); slots use the combined era formats `cas_iscas_names` and `cas_casia_old`. ISCAS 8 unusable rows now parse (39 ok, 5 nocapture).
- `cas_ucas_joomla` (UCAS CS Joomla `ul.b-listphoto`; name + 'Post:' title). The 2024-02 professors page lists 7 people on one page (no pager).
- The remaining unusable rows of ICT and CASIA (23 + 13) are all pager completeness: the plan found the first page but other pages (index_N.html) have no capture in the same half-year. Left as open gaps (no waivers).

IIE finding (stored bytes, 2026-12-02): no roster is published as static HTML in any archived era.
- 2021-2026 www.iie.cas.cn/yjdw2020/zgjkygw/ and fgjkygw2020/: `<ul id="content">` holds only a comment, 共1页 (captures 2021-06, 2023-01, 2024-06, 2026-01).
- 2016-2020: 研究队伍 redirects to yjdw_101158/brjh/; www.iie.cas.cn/yjdw_101158/yjy/ and fyjy/ hold only the table header 姓名/性别/专业技术职务/工作部门 with no rows (2018-06). The charter's old dwyjs URL is a 208-byte redirect to a research-room description (第五研究室), not a roster.
- IIE department-years therefore stay open (listing_gaps recorded in the charter). Slots point at the four real list pages so the capture evidence is stored.

## Capture chain 2
Jobs 32701857 -> 32701858 -> ... -> 32701862 (6 x 59 min, afterany, scratch/onboard-1202/cas-captures.sbatch). At 2026-12-02 19:00 link 1 was done and link 2 was in CASIA; IIE and UCAS CS rows were not yet planned (the driver works dept by dept under the shared Wayback slot, one CDX answer per 4-6 min).

## Still to do
1. When the chain ends: `listings/scripts/plan_fetch.py cas --check`; if rows are still unplanned, submit another link of the same script.
2. `tools/listing_rows.py cas` from this worktree, then `bin/atlas stage-gate cas 1`; add `listing_gaps` years for every department-year the gate lists as open (ICT/CASIA pager gaps, ISCAS 2022H2/2026H2, CASIA associate 2023H2-2024H1, UCAS CS 2016-2022H1 and lecturers, all IIE).
3. Update this report with the gate output.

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

## Still to do
1. IIE roster source and format (2016-2020 dwyjs capture is a 184-byte stub; 2021+ zgjkygw/fgjkygw2020 unsampled); UCAS CS Joomla format; then `replan.py` and another chain.
2. After the chain: `tools/listing_rows.py cas`, pager completeness (`is_paged`), `atlas stage-gate cas 1`; unresolved years stay open in listing_gaps (no waivers).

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

## Formats (tools/listing_formats.py, tests/test_cas_listing_formats.py, commit c34368319)
- `cas_thumbs` CASIA 2016-2024: 12 names per page, pager `共N页` with index_N.html (is_paged / page_links extended); 2018 sample: 9 pages.
- `cas_text_names` ISCAS: 78 researchers in the 2018 sample (free text, pairs of single-character Han pieces joined).

## Open for the next worker
1. ICT formats (old zgjgwry/fgjgwry and yjy2020 pages), CASIA new rcdw pages, ISCAS new rcdw pages: samples not fetched (the sample run was killed).
2. IIE: the 2018 dwyjs capture is a 184-byte page; the IIE roster source of 2016-2020 and what zgjkygw means must be read from captures (departments.IIE slots are placeholders, flagged in listing_gaps).
3. UCAS CS: Joomla people pages archived only from 2022-09; earlier URL eras unsearched; lecturers CDX never answered.
4. Then `listings/scripts/run_school.sh cas` as a Slurm job, `tools/listing_rows.py cas`, `atlas stage-gate cas 1`.

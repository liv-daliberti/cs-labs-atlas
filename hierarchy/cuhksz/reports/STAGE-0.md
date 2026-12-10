# CUHK-Shenzhen (cuhksz) stage 0, 2026-12-09 (task CUHKSZ-S0-1209, D-0135)

## Verified
- Primary I4210116924 "Chinese University of Hong Kong, Shenzhen", ROR 02d5ks197 (local institutions snapshot, tools/oa_institutions.py). Lineage [I177725633 CUHK, I180726961 Shenzhen University, itself].
- Parents stay unlisted and unexcluded: CUHK is atlas school `cuhk`; Shenzhen University is a lineage parent. cuhk.toml untouched (D-0139 drops its I4210116924 exclusion on agent/cuhk-sz-fix).
- I4210099586 Shenzhen Research Institute of Big Data (SRIBD): lineage only itself, separately incorporated; in no other charter -> `openalex_excluded`.
- AIRS (Shenzhen Institute of AI and Robotics for Society) and CUHK's "Shenzhen Research Institute": no OpenAlex institution in the snapshot. The regex keeps the latter out ("...Hong Kong Shenzhen Research Institute" is a negative lookahead; excluded_regex names it).
- Regex mirrors cuhk.toml (cross-tested: every must_match of one charter fails the other). DBLP dump: 177 persons, affiliation notes are all Shenzhen forms ("Chinese University of Hong Kong - Shenzhen (CUHK-SZ)", "...Hong Kong, Shenzhen, China").
- Departments: SDS (full; hosts the CS programmes, no separate CS department), SAI (full; founded 2025-02-13 per its own page, listing from 2025), ECE in SSE (affiliated; SSE teacher search is school-wide).

## Hosts (4, all wayback-only, 0 inconsistent)
robots.txt is 404 (no restriction) when fetched with curl, but the kit's Python TLS handshake to every cuhk.edu.cn host fails (SSLV3_ALERT_HANDSHAKE_FAILURE), so tools/school_hosts.py records robots "unreachable"; use = wayback-only on all four (wayback_only_suffixes = cuhk.edu.cn). ai.cuhk.edu.cn redirects to a campus login (aTrust): not used.

## Owner questions
1. SDS full vs affiliated (it also holds statistics, OR, financial engineering). Recommendation: full (fudan SDS precedent).
2. cuhk.edu.cn live access: fix the TLS handshake in school_web so hosts can be `live`? Recommendation: yes, a coordinator tooling fix; otherwise Wayback only.
3. DBLP/OpenAlex strings like "Chinese University of Hong Kong, School of Science and Engineering, Shenzhen" (4 DBLP notes) match cuhk's regex (HK), not this one. Recommendation: accept; PIs enter via domain/URL ties.
4. "The Chinese University of Hong Kong Shenzhen Research Institute" matches neither charter. Recommendation: accept.

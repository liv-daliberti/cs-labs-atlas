# MBZUAI stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099/D-0103): the whole university, single campus at Masdar City, Abu Dhabi.

## Verified
- Primary id I4210113480 (ROR 0258gkt32, AE, education) in the local snapshot; `lineage` returns no children, so the school is one id. Live ROR API not queried.
- Founded 2019, first faculty about 2020: the 2016-2019 window is empty by construction. No founded_year evidence is claimed (ids_note states it).
- Excluded ids, each read (own single-id lineage, not a parent of the school, not carried as parent by its works): Khalifa University I176601375,
  Masdar Institute I4400600953 (merged into Khalifa), Technology Innovation Institute I4210087059, Inception Institute of AI I4210116052 (G42 entity).
  G42 has no snapshot record. Mohamed bin Zayed University for Humanities has no OpenAlex record; excluded by regex and host. No related ids, no hospitals.
- Regex: 13 must_match and 17 must_not_match cases (person@ addresses only), including the Humanities university, Khalifa, Masdar, TII, Inception, G42,
  NYU Abu Dhabi, UAEU. `school_config.py --check mbzuai` passes. DBLP strings checked against the 67 persons' notes in the local dump (names appear as
  "of Artificial Intelligence", "(MBZUAI)", "of AI", "Mohamed Bin Zayed").
- Departments (all `full`, one slot each on the school-wide faculty directory with a title_filter): ML, CV, NLP, ROB, CS, SDS, CB. Affiliated: Institute of Foundation Models (no listing yet).
  Listing URLs and department page slugs are best guesses for stage 1 to verify; nothing was fetched from them.

## Hosts
mbzuai.ac.ae and www.mbzuai.ac.ae: robots.txt answers HTTP 403 to the fetcher, so `wayback-only`; `wayback_only_suffixes = ["mbzuai.ac.ae"]` covers lab subdomains. 0 inconsistent hosts.
Thesis: kind none (no repository known), robots unreachable.

## DBLP scan
`tools/dblp_affiliated.py mbzuai --pubs` (local dump): 67 persons; output in schools/mbzuai/derived/dblp-affiliated.json (untracked).

## Owner questions
1. The 2016-2019 window is empty by construction (founded 2019). Recommend keeping the window unchanged and recording the empty years as a reason, not a gap.
2. Live site is blocked (403 on robots.txt), so every listing must come from Wayback; 2020-2022 captures may be thin. Recommend proceeding Wayback-only and accepting thin early years.
3. The Institute of Foundation Models and incubators are units (affiliated, discovery source). Recommend keeping affiliated until a listing shows jointly run status.

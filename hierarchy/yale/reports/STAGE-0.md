# Yale University: stage 0 (2026-12-09, YALE-S0-1209, D-0135)

Primary I32971472 (ROR 03v76x132), first in `ids.openalex`; lineage = itself only.

## Ids
| id | name | placement |
|---|---|---|
| I4387153325 Peabody Museum, I4387152637 Tropical Resources Institute | lineage children, Yale only | in scope, swept, not listed |
| I4210087539 CLEAR | multi-institution centre (Northwestern, UChicago, Argonne...) | excluded (Northwestern already excludes it; UChicago's charter keeps it as lineage: no net change) |
| I4396570641 CZ Biohub New York | separately incorporated | excluded (as columbia.toml) |
| I4405262601 Paul Mellon Centre | London charity, abroad | excluded |
| I3089745140 Yale-NUS College | Singapore, separately constituted | excluded (in no other charter's ids) |
| I1323778983 YNHH, I4210117499 YNHHS, I2802730090 Yale Cancer Center | related, regex-only | related |
Left unlisted: Haskins Laboratories, Yale Griffin PRC, community hospitals, University of New Haven, Hyster-Yale. No other school's id is excluded.

## Units
CS full (engineering.yale.edu CS faculty page; old cpsc.yale.edu via Wayback). Affiliated: EE (separate, SEAS directory), Statistics and Data Science, Applied and Computational Mathematics (now under SEAS; applied.math.yale.edu redirects), Institute for Foundations of Data Science (center unit), Biomedical Informatics and Data Science (CS-related rule). Wayback keys for CS and EE era URLs are for stage 1; the live CS/EE pages sit behind the school-wide engineering host.

## Hosts (8): 5 live (engineering, statistics, fds, medicine, elischolar), 3 wayback-only (seas, cpsc, applied.math), 0 none.
engineering.yale.edu robots states Crawl-delay 10 but school_hosts recorded 2.0 for it (check the tool; stage 1 must use 10). computerscience.yale.edu and appliedmath.yale.edu do not resolve and were dropped. `school_hosts.py yale`: 0 inconsistent. `school_config.py --check yale`: ok. dblp_affiliated --pubs: 328 persons, no Yale-NUS/Yale-China/YNHH-only strings among them.

## Owner questions
1. Yale Cancer Center related regex-only (recommended) vs unlisted.
2. Haskins Laboratories (independent, New Haven) left out (recommended).
3. CLEAR: excluded; UChicago's charter keeps it lineage (recommend: leave, no net effect).

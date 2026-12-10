# Brown University: stage 0 (charter and config), 2026-12-09

Task BROWN-S0-1209, branch agent/brown-onboard. Scope D-0135 (refining D-0099/D-0103). No OpenAlex API call, no listing discovery.

## Verified
- Primary id I27804330 (first in ids.openalex), ROR 05gq02987, from the local snapshot institutions table (`oa_institutions.py search/lineage`); no parent.
- Regex checked against all 236 DBLP-dump persons' affiliation notes (`tools/dblp_affiliated.py brown --pubs`, local dump; 236 persons): every Brown note matches; Rhode Island College does not.
- `school_config.py --check brown` passes; `school_hosts.py brown`: 7 hosts, 0 inconsistent. Shared snapshot merge job 32802514 is COMPLETED.

## OpenAlex placement
| id | name | placement |
|---|---|---|
| I27804330 | Brown University | primary |
| I4210141202 | Rhode Island Space Grant Consortium | lineage child (Brown > NASA), excluded: multi-institution NASA state consortium |
| hospitals (Rhode Island, Miriam, Bradley, Butler, Hasbro, Women & Infants, Memorial RI, Morton, Providence VA; Lifespan, Newport) | associated "related", not lineage children | not swept, not listed (see owner question 1) |
| I2800776000 John Carter Brown Library | associated, archive | unswept |
| I4210111952 Brown Institute for Media Innovation | Stanford/Columbia look-alike | never listed (in Stanford's lineage) |

Nothing from another atlas school is in openalex_excluded. Internal units without ids (Carney Institute, Data Science Institute, ICERM, Warren Alpert Medical School) are named in the regex; ICERM is Brown-hosted and Brown-run, so internal.

## Departments and hosts
CS full (cs.brown.edu/people/faculty/); affiliated: Applied Mathematics (appliedmath.brown.edu), Data Science Institute (moved to dsi.brown.edu/about/people; datascience.brown.edu gives no DNS answer: wayback-only), Engineering (engineering.brown.edu; ECE is a track of the Division of Engineering, no separate department). Hosts: 6 live (cs, appliedmath, dsi, engineering, vivo, repository.library), 1 wayback-only. Thesis: Brown Digital Repository, robots allowed, Crawl-delay 30 (honour at stage 8). Listing URL eras not discovered (stage 1).

## Owner questions
1. Hospitals: the brief's rule (related only if lineage children) leaves all Brown-affiliated hospitals unswept; D-0135's general wording (and Duke's precedent) would list them related, regex-only. Recommendation: stay unswept at stage 0; add Rhode Island Hospital, Miriam, Butler, Women & Infants, Bradley, Hasbro, Lifespan as related if the owner wants hospital-only bylines with a Brown string counted (the regex already requires "Brown University Health"/"Warren Alpert Medical School" text).
2. Rhode Island Space Grant Consortium excluded as multi-institution; recommendation: keep.
3. Engineering is one affiliated unit covering the ECE track; recommendation: keep one unit, split by track at stage 2 if needed.

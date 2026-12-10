# Renmin University of China: stage 0 (charter and config), 2026-12-09

Task RENMIN-S0-1209, branch agent/renmin-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I78988378 (Renmin University of China, ROR 041pakw92, CN, education) read from the local snapshot institutions table; no OpenAlex API call, no live ROR query.
- Lineage: `oa_institutions.py lineage I78988378` returns the id alone (no child institutions); nothing to read, keep or exclude. Searches for Renmin, People's University, Gaoling, Sino-French and Public Security found no other RUC id.
- Placement: Beijing (Zhongguancun, Tongzhou) and Suzhou campuses in (same legal university, D-0103; no separate OpenAlex id). Sino-French Institute (joint school with French partners): no OpenAlex id, a school of RUC, teaches no computing; left under the RUC regex, flagged below. No hospitals or medical school: related ids none. Renmin Hospital of Wuhan University (I4210140357) is a Wuhan University hospital and is kept out by regex only.
- `school_config.py --check renmin`: ok (19 must_match, 22 must_not_match cases). Look-alikes covered: People's Public Security University of China, Renmin Hospital of Wuhan University (and Chinese forms), People's Friendship University of Russia, People's University of Bangladesh, PLA hospitals, the RUC-affiliated high school.
- `dblp_affiliated.py renmin --pubs` (local dump only): 331 persons. It surfaced "The High School Affiliated to Renmin University of China" (2 persons), a separate school: now excluded by lookbehind in the regex and a must_not_match case. All other notes are RUC schools; "School of Information Resource Management" (3 notes) is a different school from the School of Information, and the CS title_match avoids it.
- `school_hosts.py renmin`: 8 hosts, 0 inconsistent. Robots 404 (no rules) at info, ai, stat, www.ruc.edu.cn, crawl delay 2 s, probes ok. math.ruc.edu.cn: robots unreachable (connection failure), so use = wayback-only.

## Departments and units
- CS: School of Information (信息学院, houses Computer Science and Technology), full; info.ruc.edu.cn. AI: Gaoling School of Artificial Intelligence (founded 2019), full; ai.ruc.edu.cn, 2016-2018 recorded as pre-founding gaps.
- Affiliated: School of Statistics (stat.ruc.edu.cn), School of Mathematics (math.ruc.edu.cn). Reason: both house data-science/ML-adjacent faculty who reach stage 2 through the CS-related rule.
- Listing URL eras and formats are stage 1 work; slots are not written yet.
- Thesis: none (CNKI/Wanfang, paywalled).

## Hosts
6 live (info, ai, stat, www.ruc.edu.cn, web.archive.org, api.openalex.org), 1 wayback-only (math.ruc.edu.cn), 1 none (api.ror.org).

## Owner questions
1. Sino-French Institute stays inside RUC (no id; RUC-credited bylines). Recommend keep; it has no computing faculty.
2. Statistics and Mathematics as affiliated units. Recommend keep.
3. Gaoling 2016-2018 listing gaps assume a 2019 founding. Recommend confirm at stage 1.

## Gate
Snapshot merge job 32802514 COMPLETED (sacct 2026-12-09).

# Beihang University (beihang): stage 0 report (D-0135), 2026-12-09

Task BEIHANG-S0-1209, branch agent/beihang-onboard. Stage 0 only: no listing discovery, no captures.

## OpenAlex ids (local snapshot only; no API calls)
| id | name | placement |
|---|---|---|
| I82880672 | Beihang University (ROR 00wk2mp56) | primary, first id |
| I4391767781 | State Key Laboratory of Software Development Environment | lineage child, kept (internal national key lab) |
| I4392738276 | State Key Laboratory of Virtual Reality Technology and Systems | lineage child, kept (internal) |
| I4405266553 | Tianmushan Laboratory | lineage child, EXCLUDED: Zhejiang provincial laboratory (public institution) set up by the Hangzhou Beihang International Innovation Institute and entrusted to Beihang to manage; separately incorporated. No other atlas charter lists it. |

Related: none (no hospital or medical centre attached in the snapshot). No other atlas school's id is excluded.

## Campuses and institutes outside the university's own name
- Hangzhou Innovation Institute (Binjiang): own public-institution legal-person certificate since 2018, co-founded with the Hangzhou High-tech Zone: out.
- Hangzhou Beihang International Innovation Institute / College (Yuhang, h3i.buaa.edu.cn): public institution set up jointly by Beihang and the Hangzhou government: out (flag). The Sino-French Aeronautical School there is a non-independent Beihang unit and stays in.
- Yunnan Innovation Institute: public institution co-run with the Yunnan provincial government (registered 2018): out. Ningbo Innovation Institute: co-built with the Ningbo government, legal form stated inconsistently: out (conservative). Qingdao Research Institute: no legal-form statement found: out (conservative).
- None of these has an OpenAlex id in the snapshot; their hosts are in excluded_hosts and the Hangzhou/Tianmushan names in excluded_regex. Evidence is web search results (official institute pages and government notices), not captures.

## Regex
Matches Beihang, Beijing University of Aeronautics and Astronautics (and "&"), BUAA, the Chinese names and buaa.edu.cn hosts/emails. Must-not cases pass for BIT, NUAA, NWPU, BUPT, Beijing Jiaotong, Beijing University of Technology, Tsinghua, PKU, Beijing Normal, Civil Aviation University of China, Beijing Forestry, Tianmushan and the Chinese look-alikes, plus mail look-alikes. The Hangzhou institute strings cannot be a must_not_match case (they contain "Beihang"); they are held by excluded_regex only.

## Departments
- Full: CS (School of Computer Science and Engineering, scse.buaa.edu.cn), SE (School of Software, soft.buaa.edu.cn), AI (School of Artificial Intelligence, iai.buaa.edu.cn), CST (School of Cyber Science and Technology, cst.buaa.edu.cn). Software, AI and Cyber are computing schools in their own right (NJU and HUST precedent), not affiliated.
- Affiliated: School of Automation Science and Electrical Engineering (ev.buaa.edu.cn), School of Electronic Information Engineering (sei.buaa.edu.cn).
- Listing slots are the current by-rank/teacher list pages seen on the live nav; archive eras, formats and gaps are stage 1. Pre-2020 listing URLs of these schools were not investigated.
- The AI school's English-search host name was scai.buaa.edu.cn in the brief's guess; the real host is iai.buaa.edu.cn (scai/cyber guesses do not resolve to usable robots).

## Hosts (11)
live 10 (incl. web.archive.org and api.openalex.org, both unprobed), none 1 (api.ror.org). wayback-only 0. `school_hosts.py beihang`: 0 inconsistent; robots.txt is 404 (allowed) on every buaa.edu.cn host, no AI-agent rules, no challenge on the probes. Crawl-delay recorded 2 s (default). Thesis: kind none (CNKI/library, paywalled), robots unreachable.

## Checks
school_config --check ok; stage-gate 0 result in the final report. dblp_affiliated: see the report line.

## Owner questions
1. Hangzhou International Innovation Institute / Tianmushan Laboratory / Binjiang institute / Yunnan, Ningbo, Qingdao institutes out as separately incorporated or joint entities: recommend keep out.
2. Qingdao and Ningbo legal form unconfirmed: recommend out until confirmed.
3. School of Cyber Science and Technology as a full computing department (HUST precedent): recommend full.

## DBLP and gate
`dblp_affiliated.py beihang --pubs` (local dump): 1,843 persons (derived/dblp-affiliated.json, untracked). Affiliation notes that name the Hangzhou International Innovation Institute, Hangzhou Innovation Institute, Tianmushan Laboratory, Ningbo Innovation Research Institute and Qingdao Research Institute (about 20 persons) still say "Beihang University"; stage 2 must decide each such person from their own evidence (excluded_regex holds the entity names). Also seen: Beihang's own Beijing Advanced Innovation Centers and Sino-German Joint Software Institute (in).
`bin/atlas stage-gate beihang 0`: pass (11 hosts, 157,307 snapshot works for I82880672; the shared extension merge 32802514 had COMPLETED).

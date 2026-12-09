# Fudan University: stage 0 (charter and config), 2026-12-09

Task FUDAN-S0-1209, branch agent/fudan-onboard. Scope: D-0135 (refining D-0099/D-0103). Stage 1 not started.

## Verified (local OpenAlex institutions snapshot only; no API calls)
- Primary I24943067 "Fudan University", ROR 013q1eq08 (the snapshot's; live ROR not queried), CN, education, no parent.
- Lineage = itself + 9 children. `oa_institutions.py children-counts` shows 0 works for every id: the shared extension ext-onboard44-1209 (jobs 32802513 -> 32802514) is not merged yet, so "does Fudan's own work carry the excluded ids" must be re-read after the merge.

## Placement
| id | name | placement | why |
|---|---|---|---|
| I24943067 | Fudan University | primary | the legal university; Handan/Jiangwan/Fenglin/Zhangjiang have no separate OpenAlex id |
| I133868755 | Shanghai Medical College | in lineage, CS-related rule | the medical school; only Fudan as parent |
| I4391767673 | SKL of ASIC and System | in lineage | Fudan-only parent; computing-relevant |
| I4391768195, I4391768224, I4391768242, I4391767792 | SKLs Medical Neurobiology, Surface Physics, Genetic Engineering, Macromolecular Engineering | in lineage | Fudan-only parent; CS-related rule |
| I4210110560 | Zhuhai Fudan Innovation Research Institute | excluded | separately incorporated (own ROR) |
| I4405268197 | Greater Bay Area Institute of Precision Medicine | excluded | lineage also names Guangzhou municipal government: joint |
| I4210140493 | Collaborative Innovation Center of Advanced Microstructures | excluded | lineage names eight universities: joint |
| 11 hospitals (Zhongshan I4210127074, Huashan I4210159575, Huadong I4210099446, Public Health Clinical Center I4210106542, Stomatological I4210091343, Eye & ENT I4210112065, Children's Xiamen I4210162545, Jinshan I4210099941, Children's I4210159329, Cancer Center I4210093194, Obstetrics & Gynecology I4210146205) | related, regex-only | |
Not placed: Shanghai Fudan Microelectronics (company), Shanghai AI Laboratory, Fudan Univ. Press, Fudan affiliated secondary school.

## Regex
Strict: Fudan University / 复旦大学 / fudan.edu.cn, minus Press and the affiliated secondary/primary schools (excluded_regex also holds Zhuhai, GBA, Fudan Microelectronics). 24 must_match, 26 must_not_match (no real emails). Run against the 1,075 DBLP persons found by `dblp_affiliated.py fudan --pubs` (local dump): every Fudan-naming note matches except four that are correctly out (Fudan Microelectronics, Zhuhai Fudan Innovation Research Institute, Fudan ISTBI-ZJNU Algorithm Centre at Zhejiang Normal University, Fudan-Jilian Joint Research Center); the last two are now must_not_match cases.

## Units
Department CS = School of Computer Science (cs.fudan.edu.cn), full. Affiliated: SIST (sist.fudan.edu.cn), SDS (sds.fudan.edu.cn), ISTBI (istbi.fudan.edu.cn), Shanghai Medical College (shmc.fudan.edu.cn). No listing URLs: stage 1.

## Hosts (9)
live 7 (www, cs, sds, istbi, shmc, api.openalex.org, web.archive.org), wayback-only 1 (sist: robots unreachable/timeout), none 1 (api.ror.org). `school_hosts.py fudan`: 9 hosts, 0 inconsistent. Thesis: none (CNKI/Wanfang paywalled).

## Owner questions
1. Software School (软件学院): the brief says merged into CS; the charter has no separate entry. Recommend: leave merged, re-check at stage 1 from the CS faculty pages.
2. SDS, SIST, ISTBI as affiliated (not full) departments. Recommend: affiliated (conservative); promote SDS only if its faculty page shows a computing core.
3. The three excluded children (Zhuhai, GBA, CIAM): recommend keep excluded; revisit after the snapshot merge counts.

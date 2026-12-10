# Huazhong University of Science and Technology (hust): stage 0 (charter and config), 2026-12-09

Scope: D-0135 (refining D-0099 / D-0103). Primary OpenAlex id I47720641 (ROR 00p991c53), checked against the local snapshot; no OpenAlex API calls, no stage 1.

## Ids
- Lineage: I47720641 plus six State Key Laboratory facilities that OpenAlex files under it (Advanced Electromagnetic Engineering and Technology, Laser Technology, Coal Combustion, Digital Manufacturing Equipment and Technology, Materials Processing and Die & Mould Technology, Plastic Molding Technology); parts of the university, none computing, kept.
- Related, regex-only (hospitals): Wuhan Union Hospital I4210129222, Tongji Hospital I4210160344, HUST Hospital I4210157617. Liyuan Hospital has no OpenAlex institution in the snapshot; "Union Hospital" I4210163933 is generic and not shown to be the Wuhan one, so left out.
- Excluded: Wuhan National Laboratory for Optoelectronics I4210138186 (national laboratory, related not lineage; D-0135 national labs out); Optics Valley Laboratory I4405259042 (Hubei provincial laboratory with its own legal personality, a lineage child; separately incorporated); Huazhong Agricultural University I204823248.
- Shenzhen Research Institute and Wuxi Research Institute of HUST: no OpenAlex ids in the snapshot, separately incorporated; held by `excluded_regex` (the DBLP dump has 3 such notes, all caught). Same-name traps in must_not_match: Huazhong Agricultural, Central China Normal (Huazhong Normal), Wuhan University, Wuhan Univ. of Technology / Sci. & Tech., Tongji University (Shanghai), Huazhong Institute of Electro-Optics.
- Campuses: main (Hongshan) and Tongji Medical College (Hankou), the same legal university. Tongji Medical College is in the regex (its strings often omit HUST) and `own_units`; medicine counts only via the CS-related rule.

## Units
- Full: CS = School of Computer Science and Technology (cs.hust.edu.cn); CYBER = School of Cyber Science and Engineering (cse.hust.edu.cn), full because it is a degree-granting school whose faculty all do computing and security.
- Affiliated: School of Software Engineering (sse.hust.edu.cn; professional-degree school with faculty largely cross-listed from CS, conservative), School of Electronic Information and Communications (eic), School of Artificial Intelligence and Automation (aia). Listing URLs are stage 1 work (`listings = []`).

## Checks
- school_config --check hust: ok (12 must_match, 17 must_not_match).
- school_hosts hust: 8 hosts, 0 inconsistent. 7 live (web.archive.org; www, cs, cse, sse, eic, aia on hust.edu.cn: robots 404 = no rules, no AI-agent group, probes ok, no challenge), 1 none: faculty.hust.edu.cn (robots.txt unreachable, never fetched).
- dblp_affiliated hust --pubs (local dump): 1565 persons, 1617 affiliation notes naming HUST matched, 0 missed except "Guangdong HUST Industrial Technology Research Institute" (separate, left out) and a Tongji Zhejiang College note (not HUST). The check found "Huazhong University of Science, Wuhan" (regex now accepts it) and Shenzhen institute notes (now excluded). Output untracked.
- WNLO notes almost always also name HUST, so excluding I4210138186 loses nothing where the string names the university.
- Snapshot part of gate 0 depends on shared merge job 32802514.

## Owner questions
1. Optics Valley Laboratory (lineage child) and WNLO excluded as separate/national entities; recommend keep excluded.
2. Cyber school full, Software school affiliated; recommend keep (revisit Software after stage 1 rosters).
3. Wuxi/Shenzhen institutes excluded by regex only; recommend keep.

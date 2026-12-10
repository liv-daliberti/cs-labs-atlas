# SMU (Singapore Management University) stage 0, 2026-12-09 (SMU-S0-1209, D-0135)

## Verified
- Primary OpenAlex id I79891267 (first entry), ROR 050qmg959, from the local snapshot institutions table (no API call). Lineage holds no child.
- Scope: single-campus Singapore university; no overseas campus, no system parent.
- `school_config.py --check smu`: ok. `school_hosts.py smu`: 4 hosts, 0 inconsistent (crawl-delay 2 s on all SMU hosts, honoured by hand in probes, 5-6 s apart).
- DBLP dump (local only): 123 persons whose notes name SMU; strings seen: "Singapore Management University, Singapore", "... School of Information Systems", "... School of Computing and Information Systems", "... Living Analytics Research Centre", "Singapore Management University (SMU), Singapore". All match the regex. Other-school notes (SUTD, NUS, NTU, I2R) are former affiliations of the same people and do not match.

## Ids
- primary: I79891267. related (regex-only): I4405278031 SMU Urban Institute (own lineage, in no other charter). excluded: none.
- Nothing excluded by id: NUS and NTU are atlas schools (regex only, D-0138); SUTD, SIT, SUSS, A*STAR institutes are not in the lineage and are never swept.
- Living Analytics Research Centre (joint with CMU) and Alibaba-SMU labs have no OpenAlex institution record in the snapshot: nothing to list; the SMU id covers bylines naming SMU, a CMU-only byline stays CMU's.

## Regex
Matches "Singapore Management Univ*", "SMU" only with Singapore (comma, parenthesis or hyphen allowed), smu.edu.sg hosts, mysmu.edu. Bare SMU, Southern Methodist, Saint Mary's (Halifax), Sungkyunkwan, SUTD, SIT, SUSS, NUS, NTU, A*STAR are must_not_match; excluded_regex names Southern Methodist, Saint Mary's, Sungkyunkwan.

## Departments and units
- SCIS (School of Computing and Information Systems, formerly School of Information Systems): full. computing.smu.edu.sg is the school site (scis.smu.edu.sg 301s to it). The school has no separate CS/IS departments on its site (one people list: full-time faculty, emeritus, instructors, adjunct, visiting); one department code.
- Affiliated: School of Economics (economics.smu.edu.sg; carries statistics/econometrics; SMU has no separate statistics unit found). Lee Kong Chian School of Business, Accountancy, Law, Social Sciences are not listed.
- Listing slots are the current computing.smu.edu.sg URLs only; pre-2020 School of Information Systems hosts and Wayback eras are stage-1 work. Economics faculty URL is a guess (host challenges).

## Hosts (4)
live 1 (computing.smu.edu.sg, probe ok); wayback-only 2 (www.smu.edu.sg and economics.smu.edu.sg, Incapsula challenge); none 1 (ink.library.smu.edu.sg: repository, robots disallows /do/ for `*`, not an AI opt-out, nothing fetched). Thesis: kind none, robots disallowed.

## Owner questions
1. Is the School of Economics the right (only) affiliated unit? Recommend yes; add Lee Kong Chian School of Business analytics/operations faculty only at stage 2 by CS-related evidence.
2. Thesis repository ink.library.smu.edu.sg (Digital Commons): its OAI path is under /do/, disallowed for all agents; recommend leaving thesis kind none.

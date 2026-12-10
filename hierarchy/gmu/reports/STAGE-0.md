# George Mason University (gmu) stage 0 - 2026-12-09 (claude-gmu-s0-1209, task GMU-S0-1209)

Scope D-0135 (refining D-0099/D-0103); owner accepted worker recommendations that stay inside those rules (D-0136).
Charter `schools/gmu.toml`, status `onboarding`. No listing discovery, captures or sweeps were started (stage 1+ untouched).

## Ids (local snapshot institutions table; no API calls, live ROR not queried)
- Primary I162714631 George Mason University, ROR 02jqj7156 (education, US, no parent). Search "George Mason" returns this one id only.
- Lineage children, read and kept in lineage (units of the legal university; OpenAlex carries them under GMU, so excluding would drop their works):
  Virginia Serious Game Institute I4401041601, Roy Rosenzweig Center for History and New Media I4401200287.
- Associated, not swept, not carried by GMU works: Statistical Assessment Service I2801110650 (separate nonprofit: out).
- Related: none. GMU has no hospital or medical school; Inova Health System I116530498 and its hospitals are a separate system (not related).
- Excluded: none as ids. George Mason University Korea (Songdo) has no OpenAlex id of its own; held out by `[affiliation].excluded_regex`,
  the regex's Korea/Songdo/Incheon look-ahead, and excluded host mason.ac.kr (also gwu.edu, inova.org, virginiamason.org, gmuf.org).

## Regex
Names "George Mason University/Univ." (not followed by Korea, Songdo, Incheon), gmu.edu hosts, Volgenau School, Krasnow Institute, VSGI, RRCHNM.
`must_not_match` covers George Washington University (incl. "The"), "Mason" alone, Mason Korea / GMU Korea / George Mason University Korea,
Virginia Mason, Inova Fairfax, Virginia Tech, UVA, mason.ac.kr and gwu.edu addresses. Test addresses use person@host only.
All 292 DBLP persons found by `dblp_affiliated.py gmu --pubs` (dump 2026-09-01) have GMU notes that match the regex; none match excluded_regex.

## Departments and units
- Full: Computer Science (College of Engineering and Computing; until 2022 Volgenau School), faculty/emeriti/adjunct/affiliate pages found from the live
  cs.gmu.edu navigation (stage 1 must still check URL eras).
- Affiliated (each a separate department, not a combined EECS): ECE (separate electrical department), IST (information systems, broad), Cyber Security Engineering
  (security; conservative until stage 2 measures computing share), Statistics (method, College of Science), Computational and Data Sciences (computing as method;
  its people URL was not found: cds.gmu.edu redirects to cos.gmu.edu/cds/, a 404, so listings = [] and stage 1 locates it).

## Hosts (9; 0 inconsistent)
live 8: cs, www, cec, ece, ist, cybersecurity, statistics, science (.gmu.edu); wayback-only 1: mars.gmu.edu (robots.txt HTTP 403). none: 0.
cyse.gmu.edu redirects to cybersecurity.gmu.edu, cos.gmu.edu to science.gmu.edu. Thesis repository MARS: kind none, robots unreachable.
Local `derived/hosts.json` and `derived/dblp-affiliated.json` are untracked.

## Owner questions
1. IST and Cyber Security Engineering: affiliated (recommended) vs full. 2. Virginia Serious Game Institute and RRCHNM stay in lineage (recommended).

## Gate
Snapshot part depends on shared extension ext-onboard44-1209 (merge job 32802514); see report.

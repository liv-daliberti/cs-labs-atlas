# UNC Chapel Hill: stage 0 (charter and config), 2026-12-09

Task UNC-S0-1209, branch agent/unc-onboard. Scope: D-0135 (refining D-0099/D-0103). No stage 1 work, no OpenAlex API calls.

## Verified
- `school_config.py --check unc`: ok (36 must_match, 40 must_not_match cases, including bare "University of North Carolina", Charlotte/Greensboro/Wilmington/Asheville/Pembroke, NC State, NCCU, RTI, RENCI, Duke).
- `school_hosts.py unc`: 6 hosts, 0 inconsistent. live 1 (cdr.lib.unc.edu, Crawl-delay 8 s), none 5.
- `dblp_affiliated.py unc --pubs` (local dump): 332 persons. The first run (309) missed DBLP notes of the form "University of North Carolina, Department of Computer Science, Chapel Hill"; the regex now allows up to 90 characters between "University of North Carolina" and "Chapel Hill".

## Ids
- Primary I114027177 (ROR 0130frc33), plus child Carolina Institute for NanoMedicine I4210157879.
- Related, regex-only: UNC Lineberger I4390039329 (an OpenAlex lineage child, moved to related per D-0135), UNC Health Care I1333535994, UNC Hospitals I4210123841.
- Excluded: Lampe Joint BME I4210131205 (UNC/NC State joint), TUNL I4210090676 and TCEM I4387153507 (multi-institution), UNC Charlotte, Greensboro, Wilmington, Asheville, Pembroke and School of the Arts. None is another atlas school's id.
- UNC System I4210158053: parent, never excluded, unlisted, unswept.
- RENCI I69048370: not a UNC lineage child (OpenAlex lineage is NC State + Duke + itself; UNC lists it as "related"). Both the ncsu and duke charters exclude it, so it cannot be a UNC related id; not excluded here. Affiliated-unit candidate by byline (renci.org is robots-none).

## Hosts
cs.unc.edu, stat-or.unc.edu, sils.unc.edu, sdis.unc.edu (sds.unc.edu does not resolve; datascience.unc.edu redirects to sdis.unc.edu) and renci.org: robots disallow AI agents by name, use none (department rosters are then Wayback-only questions for stage 1, subject to the Wayback rule). cdr.lib.unc.edu live, robots allowed.

## Departments
CS full; STOR, SILS, SDS (founded 2022; slot starts 2022) affiliated; RENCI affiliated unit.

## Owner questions
1. RENCI: Duke and NC State exclude I69048370 while D-0135 calls it a UNC unit. Recommend leaving it excluded from all sweeps (UNC people reach it via the UNC byline) and not editing Duke.
2. Bare "University of North Carolina" (no campus) is not matched (17 campuses; conservative).
3. Rex Hospital (UNC Health Rex) left out. Recommend keeping it out.
4. All department hosts disallow AI agents by name, so listings can only come from Wayback, if at all.

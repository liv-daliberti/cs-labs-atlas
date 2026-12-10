# University at Buffalo: stage 0 (charter and config), 2026-12-09

Task BUFFALO-S0-1209, branch agent/buffalo-onboard. Scope D-0135 (refining D-0099 / D-0103).

## Verified
- Primary OpenAlex id I63190737 "University at Buffalo, State University of New York", ROR 01y64my43, from the local snapshot's institutions table
  (`oa_institutions.py search Buffalo --country US`, `search "State University of New York"`, `lineage I63190737`). Live ROR not queried. No OpenAlex API calls.
- `school_config.py --check buffalo`: ok. `school_hosts.py buffalo`: 6 hosts, 0 inconsistent.
- `dblp_affiliated.py buffalo --pubs` (local dump): 292 persons; 111 distinct Buffalo-bearing affiliation strings, all but one typo ("af Buffalo") and one
  employer ("M&T Bank, Buffalo") match the regex; "State University of New York (SUNY) at Buffalo" was added to the regex after this check.

## Ids
- Primary: I63190737 (first in ids.openalex). Lineage = itself plus three multi-institution NSF project children.
- Unlisted (coordinator ruling): ACCESS I4387152812, XSEDE I4210158039, CloudBank I4405259881. Neither excluded nor related: both lists act globally
  (exclusions are subtracted from every sweep; keep_work gates a related id by the listing school's regex), and UIUC sweeps ACCESS/XSEDE through its lineage.
- Excluded: Buffalo State University I115441956 (another SUNY campus, not an atlas school), Calspan-University of Buffalo Research Center I4210156279.
  No other atlas school's id is excluded.
- SUNY parent I1327163397 and Research Foundation for SUNY I4210111819: unswept, unlisted, never excluded. Stony Brook (an atlas school) is kept out by regex only.
- Associated, not lineage children, left unswept: Roswell Park I1292894508, Hauptman-Woodward I1287610024, Kaleida Health, Buffalo General, Women & Children's,
  Millard Fillmore Suburban, Sisters of Charity, ECMC, VA Western New York, Great Lakes Research Consortium.

## Regex traps (must_not_match cases, all checked)
Buffalo State (SUNY Buffalo State, "State University of New York College at Buffalo"), Canisius, D'Youville, Roswell Park, Calspan-UB centre (lookbehind),
Stony Brook, Binghamton, Albany, Oswego, bare "State University of New York", bare "Buffalo, NY", hospitals, buffalostate.edu.
Jacobs School of Medicine and Biomedical Sciences is in the regex (a school of the university). `excluded_regex` is not applied by the must_not_match test, so
Calspan is handled by a lookbehind in the regex and again in excluded_regex.

## Departments
CSE (Computer Science and Engineering, School of Engineering and Applied Sciences): full. EE: affiliated. Affiliated units: Biomedical Informatics, Mathematics,
Industrial and Systems Engineering. The ECE-style department is "Electrical Engineering" here. Listing URLs are guesses from the current site layout
(cse.buffalo.edu/people/faculty.html 301s to engineering.buffalo.edu/computer-science-engineering/people.html); stage 1 must confirm them in Wayback.

## Hosts (6): live 1, wayback-only 5, none 0
- cse.buffalo.edu live (robots 200, crawl-delay 2; people pages redirect away, `~user` pages serve; probe https://cse.buffalo.edu/~atri/).
- www., engineering., medicine., arts-sciences.buffalo.edu: robots.txt HTTP 403 (Akamai Access Denied): wayback-only.
- ubir.buffalo.edu: robots 200, probe challenged: wayback-only. Thesis robots = allowed, kind none.

## Gate
Merge job 32802514 COMPLETED. `atlas stage-gate buffalo 0`: pass, 0 open items, 6 hosts, 146,337 snapshot works of I63190737.

## Owner questions (recommendations)
1. Roswell Park and the Buffalo hospitals are associated, not lineage children: left unswept (brief). D-0099's generic "hospitals related, regex-only" would
   add them as related. Recommend leave unswept (Roswell Park is a separate institution; joint appointments are caught by "University at Buffalo" strings).
2. ACCESS / XSEDE / CloudBank: worker proposed related, regex-only; coordinator left them unlisted so UIUC's sweep is untouched (see ids_note).
3. Affiliated units (BMI, Mathematics, ISE) and their listing URLs are provisional. Recommend confirm at stage 1.

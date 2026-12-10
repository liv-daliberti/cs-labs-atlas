# Texas A&M University (tamu): stage 0 report, 2026-12-09 (task TAMU-S0-1209)

Scope: D-0135 (refining D-0099/D-0103). College Station is the school. No stage-1 work was done.

## Verified
- Primary id I91045830, ROR 01f5ytq51, read from the local snapshot's institutions table (no API call; live ROR not queried).
- `school_config.py --check tamu` passes (19 must_match, 38 must_not_match cases, including System siblings and person@ addresses).
- `school_hosts.py tamu`: 5 hosts, 0 inconsistent. `dblp_affiliated.py tamu --pubs` (local dump): 519 persons; no Qatar/Galveston/Commerce/Corpus Christi/Kingsville/Texarkana note found among the strings.

## Children and siblings
| id | placement | why |
|---|---|---|
| I58152225 Qatar | excluded (lineage child) | campus abroad |
| I4210131387 School of Law | lineage | same legal university, domestic, no computing |
| I125029298 Health Science Center | lineage | medicine only via the CS-related rule |
| I4391767840 TEES | related (regex-only) | state agency of the System; flagged |
| I164185940 Galveston | excluded | not in lineage; legal status unsettled; flagged |
| I173268674 System | not swept, not excluded (a parent is never excluded) | parent |
| Victoria, Texarkana, Kingsville, International, San Antonio, Central Texas, Corpus Christi, East Texas A&M (Commerce), West Texas A&M, Prairie View, Transportation Institute | excluded | separate universities / System agency |
AgriLife and the Forest Service have no snapshot institution record. No owned hospital exists (clinical partners are independent systems; not related).

## Departments and hosts
CSE full; ECE, ISEN and Statistics affiliated (each has its own profiles page). Hosts: live 2 (engineering.tamu.edu, artsci.tamu.edu), wayback-only 2 (cse.tamu.edu, stat.tamu.edu: robots 301), none 1 (oaktrust.library.tamu.edu: names ClaudeBot, Disallow /; HTTP 403).

## Owner questions
1. Texas A&M at Galveston: admit? Recommend out (separate OpenAlex/ROR record, own domain, negligible computing).
2. TEES: related regex-only (as placed) or lineage-full? Recommend keep related.
3. ISEN and Statistics as affiliated units: recommend keep.

# The Pennsylvania State University (psu), stage 0: charter and config

Date 2026-12-09. Branch `agent/psu-onboard` (not landed). Status stays `onboarding`. Scope: D-0135 (refining D-0099/D-0103). Task PSU-S0-1209.

## Ids (local OpenAlex snapshot only; no API calls; ROR relationships not queried live)
- Primary I130769515 (ROR 04p491231), first in `ids.openalex`.
- In scope, lineage children: Greater Allegheny I4405270512 (McKeesport campus; same legal university, not ranked separately); Applied Research Laboratory at Penn State I4388482640 (University Park research unit, Navy UARC; not a national lab, not a separate entity).
- Excluded lineage children (consortia/joint, not computing): Pennsylvania Sea Grant I4210128234, Pennsylvania Space Grant Consortium I4210109596, Center for Dielectrics & Piezoelectrics I4210150080 (joint NSF centre with NC State).
- Related, regex-only: Penn State Milton S. Hershey Medical Center I82783531.
- Erie-Behrend and the other Commonwealth campuses have no OpenAlex institution in the snapshot; Erie-Behrend is excluded by regex lookahead, `excluded_regex` and excluded host `behrend.psu.edu`.

## Computing units
- EECS (School of Electrical Engineering and Computer Science, formed 2023): full; slots CSE era (to 2023) and EECS era. IST: affiliated (information school, as UMSI / Illinois iSchool). Pre-2023 EE: affiliated unit. Listing URLs other than the EECS page and the IST directory (both probed live, HTTP 200 after redirect) are best-known and unverified; stage 1 settles them.

## Checks
- `school_config.py --check psu`: ok (31 must_match, 36 must_not_match).
- `school_hosts.py psu`: 6 hosts, 0 inconsistent: live 4 (www.eecs, ist, www.arl [Crawl-delay 10], etda.libraries), wayback-only 2 (www.cse, www.ee legacy). Thesis repository ETDA: robots allowed. No host names AI agents in robots.
- `dblp_affiliated.py psu --pubs` (local dump): 573 persons, 609 distinct affiliation strings. Regex matches 182 of 185 Penn-State-like strings; the 3 refused are York College of Pennsylvania, Temple CIS and University of Pennsylvania (correct). One Behrend string ("Pennsylvania State University, Behrend College, ... Erie") was caught by the IST alternative and fixed (lookahead; test added).

## Owner questions
1. Other Commonwealth campuses (Harrisburg, Abington, Altoona, Berks, ...) and Greater Allegheny are admitted as the same legal university (D-0099/D-0103); only Erie-Behrend is out. Confirm, or restrict to University Park.
2. ARL placed in scope as a university unit (Navy UARC); confirm.
3. IST affiliated rather than full; confirm.
4. Hershey/College of Medicine: related, regex-only, medicine via CS-related rule.

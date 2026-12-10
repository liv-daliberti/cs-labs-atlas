# North Carolina State University: stage 0 (charter and config), 2026-12-09

Task NCSU-S0-1209, branch agent/ncsu-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I137902535 (North Carolina State University, ROR 04tj63d06, US, education) read from the local snapshot institutions table; no OpenAlex API call, no live ROR query.
- `school_config.py --check ncsu`: ok (22 must_match, 34 must_not_match cases; test addresses are person@ style).
- `school_hosts.py ncsu`: 6 hosts, 0 inconsistent (all robots allowed, no AI-agent group, no challenge; Crawl-delay 2 s). The www.csc / www.ece / www.ise hosts 301 to the bare hosts and the ECE faculty URL is ece.ncsu.edu/faculty/; the charter uses the new hosts (old www hosts keep their Wayback keys for stage 1).
- `dblp_affiliated.py ncsu --pubs` (local dump dblp-2026-09-01 only): 351 persons; 343 have a note matching the regex, 8 are matched by a ncsu.edu url only. Every other note that names North Carolina is UNC Chapel Hill / Charlotte / Wilmington (correctly out). Three NC State notes name the UNC/NCSU Joint Department of Biomedical Engineering and still lead with NC State, so they match.

## OpenAlex placement
- Primary: I137902535 (its own lineage is itself). Related: none (no medical school or hospital system).
- Parent University of North Carolina System I4210158053: never excluded, unswept and unlisted. Other UNC System universities are separate schools (regex negatives, excluded hosts).
- In lineage, left in scope (NC State units): Nonwovens Institute I4392738312, CMAST I4403928203, NC State Climate Office I4402554079.
- Excluded (joint / consortium / separately incorporated): NC Sea Grant I4210107920, Lampe Joint Dept of Biomedical Engineering I4210131205, NC Space Grant I4210141522, Center for Dielectrics & Piezoelectrics I4210150080, Triangle Center for Evolutionary Medicine I4387153507, Southeast CASC I4387156256, NC Institute for Climate Studies I4405260993, PowerAmerica I4405280215, RENCI I69048370, RTI International I180297670 / RTI Health Solutions I4210120329 / RTI Press I4396570550 / NSF CI Compass I4396570572, TUNL I4210090676.
- Not in lineage, not swept: SAS Institute I122754148, NC Biotechnology Center I2799790446 (regex negatives only).

## Departments
- Computer Science (College of Engineering): full. Slot csc.ncsu.edu/people/.
- Affiliated: ECE (ece.ncsu.edu/faculty/; the separate EE/CE department), Statistics (College of Sciences; statistical computing and data science core), Industrial and Systems Engineering (Fitts Department; operations research and optimization used in ML), Institute for Advanced Analytics (Graduate School; MS in Analytics, data-science teaching).
- Only the first listing slot per department is set; listing eras are stage 1 work.

## Hosts
6 live (csc, ece, statistics.sciences, ise, analytics, repository.lib), 0 wayback-only, 0 none. Thesis: NC State Libraries Repository (DSpace), robots allowed.

## Owner questions
1. Excluding NC Sea Grant, NCICS, PowerAmerica and the Space Grant Consortium as consortium entities hosted at NC State (D-0135 joint-entity rule). Recommend keep excluded; their authors still count through NC State appointments.
2. The four affiliated units beyond ECE (Statistics, ISE, IAA). Recommend affiliated; IAA is a teaching institute with few research faculty and may be dropped at stage 1 if its listing is thin.
3. UNC/NCSU Joint Department of Biomedical Engineering: id excluded, but raw strings leading with NC State still match the regex. Recommend keep.

## Gate
`atlas stage-gate ncsu 0`: pass (6 hosts, 213,721 snapshot works; merge job 32802514 COMPLETED).

# TU Wien: stage 0 (charter and config), 2026-12-09

Task TUWIEN-S0-1209, branch agent/tuwien-onboard. Scope: D-0135 (refining D-0099/D-0103). Stage 1 not started.

## Verified (local OpenAlex institutions snapshot only; no API calls)
- Primary I145847075 "TU Wien", ROR 04d836q62 (the snapshot's; live ROR not queried), AT, education, no parent. Lineage = itself + 2 children; CSH is only an OpenAlex "related" record.
- Child counts were not re-read: the shared extension (job 32802514) is merged separately; re-read the excluded ids against TU Wien's own works after the merge.

## Placement
| id | name | placement | why |
|---|---|---|---|
| I145847075 | TU Wien | primary | the legal university (not excluded) |
| I4210100980 | Vienna Center for Quantum Science and Technology | excluded | joint: lineage TU Wien + University of Vienna + Austrian Academy of Sciences |
| I4210105054 | Christian Doppler Laboratory for Thermoelectricity | excluded | joint TU Wien / University of Vienna CD laboratory (facility) |
| I4210112164 | Complexity Science Hub | excluded | separate association, OpenAlex "related" only (D-0135 names CSH) |
Out by regex and excluded_regex only (own lineages, never swept): University of Vienna, MedUni Vienna, WU, BOKU, IST Austria, Austrian Academy of Sciences, AIT, SBA Research, Vet Med Vienna. No TU Wien hospital or medical school exists. None of the excluded ids is in another charter or the campaign's primary-ids.json.

## Regex
Strict: Technische Universität Wien (also -en/-er, ae/ä), Technical University (of) Vienna, Vienna University of Technology, University of Technology Vienna, "TU Wien/Vienna" (TU case-sensitive, so "tuwien" in other text is not a hit), tuwien.ac.at / tuwien.at hosts and addresses. 30 must_match, 36 must_not_match (University of Vienna, Universität Wien, MedUni, WU, FH Technikum Wien, BOKU, IST Austria, OeAW, AIT, SBA, CSH, other TUs, look-alike domain; addresses are person@domain). excluded_regex carries lookbehinds so "Technische Universität Wien" and "Technical University of Vienna" are not read as "Universität Wien" / "University of Vienna" (first draft collided; fixed).
`dblp_affiliated.py tuwien --pubs` (local dump): 470 persons; of their affiliation strings 463 match the regex and none also hits excluded_regex; 13 hit only excluded_regex (University of Vienna, WU, AIT, IST Austria, SBA); one typo string "TW Wien, Austria" is not matched (left out deliberately).

## Units
INF (Faculty of Informatics) = full; ECE (Faculty of Electrical Engineering and Information Technology, ETIT) = affiliated; MATH (Faculty of Mathematics and Geoinformation) = affiliated, because its computing-relevant work (scientific computing, numerical analysis, geoinformation) is method rather than the faculty's object. One provisional listing slot each (informatics.tuwien.ac.at/people/, www.tuwien.at/etit, www.tuwien.at/en/mg), format empty; stage 1 fixes URLs and eras. No affiliated_units beyond the three faculties.

## Hosts (3 live, 0 inconsistent)
informatics.tuwien.ac.at (robots 200, Crawl-delay 2), www.tuwien.at (200, 2), repositum.tuwien.at (200, 5). etit.tuwien.ac.at and www.tuwien.ac.at only redirect (301) to www.tuwien.at and are not listed; Wayback reads for old hosts need no entry. No robots group names ClaudeBot/anthropic-ai. Thesis: reposiTUm (DSpace), robots allowed, no collection at stage 0.

## Owner questions
1. Mathematics and Geoinformation as affiliated (not full). Recommend affiliated.
2. Excluding CSH, VCQ and the CD laboratory (joint or separate). Recommend keep excluded.

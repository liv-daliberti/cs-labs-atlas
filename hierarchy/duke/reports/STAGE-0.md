# Duke University: stage 0 (charter and config), 2026-12-09

Task DUKE-S0-1209, branch agent/duke-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done.

## Verified
- Primary id I170897317 (Duke University, ROR 00py81415, US, education) read from the local snapshot institutions table; no OpenAlex API call, no live ROR query.
- `school_config.py --check duke`: ok (24 must_match, 33 must_not_match cases).
- `school_hosts.py duke`: 5 hosts, 0 inconsistent (cs, ece, stat, scholars, dukespace; all robots allowed, no AI-agent group, no challenge; crawl delay 2 s).
- `dblp_affiliated.py duke --pubs` (local dump only): 469 persons; every Duke note matches the regex except Duke Kunshan notes (correctly out); one miss found ("Duke Center for Health Informatics") and fixed in the regex.

## OpenAlex placement
- Primary: I170897317 (its own lineage is itself).
- Excluded (lineage children read first; a lineage sweep would take them): Duke Kunshan University I4210159968 (China); Duke-NUS Medical School I4210126319 and SingHealth Duke-NUS AMC I4210097409 (Singapore); RTI International I180297670, RTI Health Solutions I4210120329, RTI Press I4396570550, NSF CI Compass I4396570572 (independent nonprofit); TUNL I4210090676 (consortium); Renaissance Computing Institute I69048370 (UNC-led); Triangle Center for Evolutionary Medicine I4387153507 (consortium).
- Related, regex-only: Duke University Health System I4210144876, Duke University Hospital I4210153043, Children's I4210132277, Duke Medical Center I4210126298, Raleigh I4210107628, Regional I2801279066, Cancer Institute I4390039326, plus Duke Institute for Health Innovation I4210124077 and Duke Lemur Center I4405273150.
- Never swept: Durham VA I4210139568, Lord Foundation, two LTER sites, forensic statistics centre (OpenAlex "associated" only); Duke Energy, Doris Duke, Duke Endowment (look-alikes).
- children-counts shows 0 works for every id (snapshot property, as for NYU), so it is not evidence.

## Departments
- CS (Trinity College of Arts and Sciences): full; primary, secondary (courtesy), adjunct and visiting, emeriti slots on cs.duke.edu.
- ECE (Pratt): affiliated (separate from CS). Statistical Science: affiliated.
- Duke AI units (ai.duke.edu) and the Robotics Initiative have no faculty listing of their own (ai.duke.edu/people and /faculty are 404; the robotics host did not resolve), so none is a unit. Listing URLs for 2016-2026 eras are stage 1 work.

## Hosts
5 live (cs, ece, stat, scholars, dukespace), 0 wayback-only, 0 none. Thesis: DukeSpace (DSpace 7), robots allowed.

## Owner questions
1. Duke Kunshan and Duke-NUS excluded (abroad/separately incorporated). Recommend keep.
2. Related hospitals plus DIHI and the Lemur Center as regex-only related ids. Recommend keep.
3. Statistical Science affiliated vs full. Recommend affiliated (not a computing department).
4. Duke University Press (a publisher) is kept out of the main regex by a lookahead. Recommend keep out.

## Gate
Snapshot merge job 32802514 was PENDING at 2026-12-09 18:40; the snapshot part of gate 0 waits on it.

# Technische Universität Darmstadt: stage 0 (charter and config), 2026-12-09

Task TUDARMSTADT-S0-1209, branch agent/tudarmstadt-onboard. Scope D-0135 (refining D-0099 / D-0103). No stage 1 work was done (no listing discovery, captures or formats).

## Verified
- Primary id I31512782 (Technische Universität Darmstadt, ROR 05n911h24, DE, education, own root) read from the local snapshot; ROR API checked once (active; three ROR children, same as the snapshot lineage).
- `school_config.py --check tudarmstadt`: ok (27 must_match, 33 must_not_match cases, incl. person@ addresses, Hochschule Darmstadt/h_da, Fraunhofer/ATHENE/GSI/DFKI/Merck "Darmstadt" strings, other Technische Universitäten).
- `school_hosts.py tudarmstadt`: 5 hosts, 0 inconsistent (robots allowed everywhere, no AI-agent group, no challenge; Crawl-delay 2 s on the department hosts, 5 s on TUprints; the three department roots answer 302, so probes use the redirect targets).
- `dblp_affiliated.py tudarmstadt --pubs` (local dump only, run in the foreground): 540 persons, 504 with an affiliation note; every TU Darmstadt note matches the regex; unmatched notes are other or former employers (Fraunhofer IGD Darmstadt strings correctly out).
- `stage-gate tudarmstadt 0`: PASS (5 hosts, 95,627 snapshot works; merge job 32802514 had COMPLETED).
- Tooling bug seen: `atlas new-school --name` with a non-ASCII name crashes (re.subn bad escape \u from json.dumps in tools/new_school.py line 62); the charter was created with an ASCII name and the name set by hand.

## OpenAlex placement
- Primary: I31512782. Related: none (no medical school or hospital of its own). ROR on file.
- Lineage children read: ULB Darmstadt I4405263218 (central library of the university; kept in the lineage sweep, not excluded); hessian.AI I4392021234 and ZEVEDI I4401041591 (Hessian multi-university centres): excluded.
- Excluded for the record (D-0135, separately incorporated or joint): ATHENE I4210135606 and CASED I4394709159, Fraunhofer SIT I4210133470, IGD I3019423309, LBF I4210093342, GSI I169556180, Hochschule Darmstadt I107257983. The Fraunhofer-Gesellschaft (I4923324) and Helmholtz (I1305996414) parents are not excluded. No other atlas school's id is excluded (grep over schools/*.toml and the campaign list).
- Associated, never swept: TU9, Responsible Electronics in the Climate Change Era, NHR-Verein, Ernst-Schröder-Zentrum. DFKI Darmstadt has no own id here. Look-alikes: Klinikum Darmstadt, Merck KGaA Darmstadt.

## Departments
- Computer Science (FB 20, informatik.tu-darmstadt.de): full; provisional slot on /fb20/professuren_und_gruppenleitungen/index.de.jsp (200, live, 2026-12-09); URL eras are stage 1's.
- Electrical Engineering and Information Technology (FB 18, etit.tu-darmstadt.de): affiliated; /fachbereich/professuren_etit/ is the professor list.
- Mathematics (FB 04) with the Centre for Cognitive Science (www.tu-darmstadt.de/cogsci): affiliated, code CCS. Reason: cognitive science and mathematical computing overlap computing only in part; the CS-related rule decides each person.
- Thesis repository: TUprints (DSpace 7), robots allowed, Crawl-delay 5, search/discovery paths never read.

## Hosts
5 live (informatik, etit, mathematik, www.tu-darmstadt.de, tuprints), 0 wayback-only, 0 none.

## Owner questions
1. hessian.AI and ZEVEDI excluded as joint Hessian centres; ULB kept as a university unit. Recommend keep.
2. FB 04 is Mathematics; the Centre for Cognitive Science is a separate university centre. Charter treats them as one affiliated unit (CCS). Recommend keep.
3. ATHENE and the Fraunhofer institutes are out by id and by absence of a regex match; dual-affiliated TU professors still count through their TU Darmstadt string. Recommend keep.

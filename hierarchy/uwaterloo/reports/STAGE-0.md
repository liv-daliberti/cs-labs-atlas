# University of Waterloo: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

6 consistent charter hosts; 157,318 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# University of Waterloo onboarding, stage 0 - 2026-12-02

`uwaterloo`, University of Waterloo, status `onboarding`, order 1103. Registers the school and its sources; no PI, student, paper or website coverage is claimed.

## Scope (D-0099, NYU/UCSD default)
- OpenAlex I151746483 (ROR https://ror.org/01aff2v68), verified on the local 2026-10-14 snapshot with `oa_institutions.py search` and `lineage` (live ROR API not queried). Lineage: itself plus one child, Future Cities Institute I4405254419 (a Waterloo institute; kept, `openalex`).
- Related, regex-only: Grand River Hospital I2800091341. Never adds a PI.
- Not swept: St. Jerome's University I118702644 (federated college, OpenAlex 'related'); Conrad Grebel, Renison and United have no OpenAlex institution record. Perimeter Institute I183974707 and the Vector Institute are separate institutions (excluded; joint people count only through a Waterloo appointment). Ontario Advanced Manufacturing Consortium and Canadian Association for Leisure Studies are OpenAlex associations that are not Waterloo bodies.
- No lineage parent is excluded (wave-1 lesson): `openalex_excluded` is empty. Look-alikes handled by regex only: Wilfrid Laurier, Conestoga, Waterloo (Belgium, Iowa).
- Domestic campuses (Stratford, Cambridge, Kitchener) are the same legal university and stay in scope (D-0103 precedent); they have no OpenAlex id.

## Regex tests
`school_config.py --check uwaterloo`: ok (19 must_match, 21 must_not_match). Tested against the 743 persons of `dblp_affiliated.py uwaterloo --pubs`: every DBLP affiliation naming 'Waterloo' without the university (Perimeter Institute x2, Wilfrid Laurier, Borealis AI, NRC, Luminand) is rejected and each is a must_not_match case; no string matching `regex` also names an excluded body. `excluded_regex` only blocks a raw string that has no university match (cs_related_candidates semantics), so 'Renison University College, University of Waterloo' still counts for Waterloo.

## Departments (judged under D-0099 and the NYU/UCSD charters)
- CS (Cheriton School of Computer Science): full.
- ECE: kept as a department with `coverage = "affiliated"` and listing slots (computer engineering, ML, systems; recommended full, see owner question).
- C&O, STAT, SYDE, IQC: departments with `coverage = "affiliated"` and slots (computing is the object or method of part of their faculty: cryptography, optimization, ML/statistics, vision/HCI, quantum information).
- AMATH and CPI: affiliated units with listing URLs only (no 2016-2021 complete source; CPI starts 2022). Centres (IQC, CPI) are in `center_units`.

## Host gate
`school_hosts.py uwaterloo`: 6 hosts, 0 inconsistent. cs.uwaterloo.ca, uwaterloo.ca, ece.uwaterloo.ca live (no challenge; Crawl-delay treated as 2 s); math.uwaterloo.ca (302 to uwaterloo.ca/math), iqc.uwaterloo.ca (no live answer) and uwspace.uwaterloo.ca (Anubis proof-of-work challenge on a plain request) are wayback-only. UWSpace therefore has no live thesis adapter (`[thesis].robots = unreachable`).

## Data steps and jobs
- `dblp_affiliated.py uwaterloo --pubs`: 743 persons (login host, nice).
- OpenAlex snapshot extension (`OA_DATE=2026-10-14`): filter array 32702234 (tasks 1 and 2 failed in 4 s because node013's /tmp was full: tar could not extract the code snapshot; task 8 hit the 59-minute limit at 150/151 parts), reruns 32702440 (tasks 1,2) and 32702856 (task 8, node011 excluded), merge 32702857 COMPLETED. `ext-uwaterloo.manifest.json`: works 157,318, work_inst 157,441, authors 52,627 (the manifest shows work_author 0 and institutions 0 as for earlier extensions). The first merge 32702441 failed because 15 of 16 parts existed.
- `atlas stage-gate uwaterloo 0`: PASS (hosts 6, snapshot works 157,318).

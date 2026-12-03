# Nanjing University: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

9 consistent charter hosts; 216,260 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Nanjing University (nju), stage 0: charter and config

Date: 2026-12-02. Branch `agent/nju-onboard` (not landed). Status stays `onboarding`. Scope: owner decisions D-0099 (main campuses) and D-0103 (Suzhou campus).

## Scope decisions applied
- Excluded (lineage children): Nanjing University Jinling College I4405282118, JHU-NJU Center for Chinese and American Studies I4210162165 (D-0099). Their people enter only through the affiliation regex.
- Related, regex-only: Drum Tower Hospital I4210111013, Nanjing General Hospital I2799773085, Kunshan TCM Hospital I4210124018 (D-0099).
- Suzhou campus: in scope (D-0103); OpenAlex holds no separate institution, the same name and regex cover it. School of Intelligence Science and Technology (is.nju.edu.cn) is a full department (IS); School of Intelligent Software and Engineering (ise.nju.edu.cn) is an affiliated unit.
- Departments: CS (full), AI (full), SE Software Institute (full, wayback-only host), IS (full). Affiliated units ISE, ESE.

## Ids
OpenAlex I881766915, ROR 01rxvg760 (from the snapshot; ROR API not queried). Lineage = itself + 10 children; 8 kept (State Key Lab for Novel Software Technology I4391768078 and seven other NJU state labs/centres), 2 excluded (above). Details in the charter `ids_note`.

## Checks
- `school_config.py --check nju`: ok (14 must_match, 25 must_not_match cases).
- `school_hosts.py nju`: 9 hosts, 0 inconsistent. Wayback probe left empty (convention; the earlier probe URL returned 302). software.nju.edu.cn robots answers 302, so `wayback-only`.
- DBLP regex check: `dblp_affiliated.py nju --pubs` (Slurm 32691333, 876 persons, 812 by note, 63 note+URL, 1 URL only). Every note-matched person has at least one affiliation note that the charter regex accepts and the excluded regex rejects (0 failures). Notes naming Jinling Hospital, Nanjing University Medical School, Soochow, Jinling Institute of Technology, Nanjing Institute of Technology and Southeast University do not match the regex unless they also say "Nanjing University".
- Snapshot extension: filter array 32691241 (16 tasks) and merge 32691242, all COMPLETED; no OpenAlex credits.
- `atlas stage-gate nju 0`: **pass** (9 hosts, 216,260 snapshot works).

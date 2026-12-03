# University of Pennsylvania: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

13 consistent charter hosts; 457,262 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# University of Pennsylvania (upenn), stage 0: charter and config

Date: 2026-12-02. Branch `agent/upenn-onboard` (not landed). Status stays `onboarding`. Scope: owner decision D-0099 (NYU/UCSD default: main campus; Perelman School of Medicine only through the CS-related rule; hospitals related, regex-only).

## Scope decisions applied
- Departments: Computer and Information Science (CIS, SEAS) is the one full-coverage department. Electrical and Systems Engineering (ESE) and Statistics and Data Science (Wharton) are affiliated units (UCSD model: ECE/HDSI are affiliated units; NYU lists ECE as full, see owner question). Affiliated units for discovery: GRASP, Warren Center, PRECISE. Wharton beyond Statistics and Data Science is out unless a person passes the CS-related rule.
- Ids: OpenAlex I79576946 (ROR 00b30xv10; lineage = itself + Penn Center for AIDS Research I4210127693, kept). Related, regex-only: UPHS I4210143392, HUP I2799810409, Penn Presbyterian I14334203, Pennsylvania Hospital I2800191209, Graduate Hospital I2801219303, Abramson Cancer Center I4390039297, CHOP I1335321130. Excluded: Penn Press I4394709250. Good Shepherd Penn Partners, Philadelphia VA and ARIT left unswept (see charter ids_note).
- Hosts (13, 0 inconsistent): the SEAS site moved (www.seas.upenn.edu -> www.engineering.upenn.edu, directory.seas -> directory.engineering); the old hosts stay as wayback-only. CIS people moved /people/faculty/ -> /faculty/.

## Checks
- `school_config.py --check upenn`: ok (28 must_match, 38 must_not_match cases; Penn State, Indiana/California/Cheyney and the other State System "University of Pennsylvania" names, Penn Press, upenn.edu.cn).
- `school_hosts.py upenn`: 13 hosts, 0 inconsistent.
- DBLP: `dblp_affiliated.py upenn --pubs` (Slurm 32702165): 476 persons (355 by note, 118 note+URL, 3 URL only). 0 note-matched persons fail the charter regex; the only excluded/near-miss note is "Pennsylvania State University, PA, USA" (rejected by the regex and excluded_regex).
- Snapshot extension (OA_DATE=2026-10-14): filter array 32702147 (tasks 0-4, 11, 12, 15 completed; tasks 5-10, 13, 14 failed on node010 local /tmp full, as at UW-Madison), reruns 32702466 (tasks 6, 7 failed: node013 /tmp full) and 32702747 (tasks 6, 7), merge 32702886 afterok:32702747 (468,928 works in the merge manifest). Original merge 32702148 and 32702748 cancelled (never satisfiable).
- `bin/atlas stage-gate upenn 0`: **PASS** (13 hosts, 457,262 snapshot works).

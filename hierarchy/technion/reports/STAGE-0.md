# Technion - Israel Institute of Technology: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

8 consistent charter hosts; 122,346 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Technion - Israel Institute of Technology (technion), stage 0: charter and config

Date: 2026-12-03. Branch `agent/technion-onboard` (not landed). Status stays `onboarding`. Scope: owner decision D-0099 (NYU/UCSD default: main campus, medicine via the CS-related rule, hospitals related and regex-only).

## Scope decisions applied
- Kept: Technion I174306211 (ROR 03qryx823, snapshot id; the live ROR API was not queried). Its lineage is itself with NO children; the Taub Faculty of Computer Science, Viterbi Faculty of Electrical and Computer Engineering, Faculty of Data and Decision Sciences (formerly Industrial Engineering and Management), Mathematics and the Rappaport Faculty of Medicine have no OpenAlex institution of their own.
- Related, regex-only: Rambam Health Care Campus I2801301638 and Bnai Zion Medical Center I4210113309 (OpenAlex "associated"). They never add a PI.
- Excluded: Guangdong Technion-Israel Institute of Technology I4210138813 (GTIIT, Shantou; overseas branch campus; a separate OpenAlex record, not a lineage child). The Jacobs Technion-Cornell Institute (Cornell Tech, New York) belongs to Cornell under D-0057: `excluded_regex`, excluded hosts tech.cornell.edu / jacobs.cornell.edu. American Technion Society I4405270845 (US fundraising nonprofit) is never swept.
- Departments: CS (full, Taub Faculty); ECE (affiliated, Viterbi Faculty, per the coordinator's separate-ECE precedent). Affiliated discovery units: Data and Decision Sciences (ie.technion / dds.technion), Mathematics, Rappaport Faculty of Medicine.

## Checks
- `school_config.py --check technion`: ok (28 must_match, 28 must_not_match cases; Guangdong, GTIIT and Technion-Cornell strings are refused by lookbehinds/lookaheads and `excluded_regex`).
- DBLP: `dblp_affiliated.py technion --pubs` (Slurm 32705821): 201 persons. Every distinct DBLP affiliation string naming Technion (about 30 spellings: "Technion - Israel Institute of Technology, Haifa, Israel", "Technion, Haifa, Israel", ...) matches the regex; none of the non-Technion Israeli strings (Tel Aviv, Bar-Ilan, Ben-Gurion, Weizmann, Ariel, Intel/Google Haifa) does.
- `school_hosts.py technion`: 8 hosts, 0 inconsistent. cs.technion.ac.il is not a host of its own (it answers http 301 to www.cs.technion.ac.il, whose robots.txt is a 404 = allowed). ece, dds, math, md, www.technion.ac.il: live, robots allow, probe ok. ie.technion.ac.il and ee.technion.ac.il: connection timeout from the cluster, so `wayback-only`.
- Snapshot extension (OA_DATE=2026-10-14, no OpenAlex credits): filter 32706589 tasks 0-6 and 10-15 COMPLETED; tasks 7-9 FAILED in 18 s on node805 ("database or disk is full") and were rerun as 32706777 (excluding node805, all COMPLETED); merge 32706780 COMPLETED (the pipeline's own merge 32706590 was cancelled: its afterok dependency could never be met). Manifest: works 122,586, work_inst 133,908, authors 41,036, no OpenAlex credits.
- `atlas stage-gate technion 0`: **pass** (8 hosts, 122,346 snapshot works).

# The University of Edinburgh: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

10 consistent charter hosts; 305,066 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# The University of Edinburgh (edinburgh), stage 0: charter and config

Date: 2026-12-02. Branch `agent/edinburgh-onboard` (not landed). Status stays `onboarding`. Scope: owner decision D-0099 (NYU/UCSD default: the University only; medical faculty only through the CS-related rule; hospitals related, regex-only; separately incorporated or joint bodies excluded).

## Scope decisions applied
- Ids: OpenAlex I98677209 (ROR 01nrxwf90, checked on the live ROR v2 API too; lineage = itself + 19 children). Kept children: Roslin Institute (part of the University), Edinburgh Cancer Research, MRC HGU, the MRC centres, IGC, Wellcome Centre for Cell Biology, BHF CVS, QMRI, Asthma UK Centre, SLS-DSU. Excluded children (conservative): ZJU-UoE Institute (joint, overseas), SUERC (joint with Glasgow), ICMS (separate charity), Maxwell Institute (joint with Heriot-Watt), Smart Data Foundry (separately incorporated), South-East Scotland School of Anaesthesia, SCPHRP. Related, regex-only: Royal Infirmary, Western General, St John's, Royal Hospital for Children and Young People, Royal Edinburgh Hospital. Look-alikes in the excluded list: Edinburgh Napier I251738, Edinburgh College I3130638677. Edinburgh College of Art is part of the University (the DBLP note 'University of Edinburgh, Edinburgh College of Art' is in scope).
- Departments: Informatics (full; the school-wide staff directory, institutes ICSA/IANC/ILCC/LFCS/IPAB/CISA are parts of it). Affiliated units: Engineering (IMNS), Mathematics (OR/statistics) with one unit listing each; Bayes Centre and Edinburgh Futures Institute are discovery-only units (no list page).
- Hosts (10, 0 inconsistent): people.inf.ed.ac.uk, informatics.ed.ac.uk, www.inf.ed.ac.uk and the www.ed.ac.uk and bayes-centre.ed.ac.uk Drupal sites challenge the project's fetcher, so they are wayback-only; www.maths.ed.ac.uk (now webhomes.maths.ed.ac.uk, Crawl-delay 21600, disallowed) is wayback-only; era.ed.ac.uk robots.txt names AI agents with Disallow: / so it is `none` (thesis kind none, robots disallowed-for-ai-agents); live: eng.ed.ac.uk, efi.ed.ac.uk, www.research.ed.ac.uk (Crawl-delay 5).

## Checks
- `school_config.py --check edinburgh`: ok (13 must_match, 17 must_not_match: Napier, Heriot-Watt, Edinburgh University Press, Edinburgh College, Royal Society/College of Surgeons of Edinburgh, Queen Margaret, Glasgow/Aberdeen, hw.ac.uk, napier.ac.uk, bed.ac.uk, inf.ed.ac.uk.example.org).
- `school_hosts.py edinburgh`: 10 hosts, 0 inconsistent.
- DBLP: `dblp_affiliated.py edinburgh --pubs` (Slurm 32705432): 565 persons, 575 distinct affiliation strings, 134 match the charter regex. Near misses are Heriot-Watt (excluded) and non-university Edinburgh bodies. Found and fixed: an `edinburgh college` term in excluded_regex wrongly excluded 'University of Edinburgh, Edinburgh College of Art'.
- Snapshot extension (OA_DATE=2026-10-14): filter array 32705427 (16 tasks, 35-46 min, all COMPLETED), merge 32705428 COMPLETED. `stage-gate edinburgh 0` snapshot_works = 305,066.
- `bin/atlas stage-gate edinburgh 0`: **PASS** (10 hosts, 305,066 snapshot works).

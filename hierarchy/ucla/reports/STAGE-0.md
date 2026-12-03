# University of California, Los Angeles: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

14 consistent charter hosts; 531,675 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# UCLA stage 0 (2026-12-02): gate PASS

Scope D-0099 (NYU/UCSD default, UCLA is its own school). OpenAlex I161318765 / ROR 046rm7j60 (snapshot + ROR v2 API). Lineage children kept: UCLA CTSI I4400573288, Higher Education
Research Institute I4405266468. Excluded children (joint / multi-institution, owner to confirm): California NanoSystems Institute I142207940 (UCLA-UCSB), NSF-Simons AI Institute for
Cosmic Origins I4405256350. The parent I161318765 is not excluded. Related, regex-only: UCLA Health I2799798094, UCLA Medical Center I2801403999, Ronald Reagan UCLA Medical Center
I2801272649, Mattel Children's Hospital I4210134385. Harbor-UCLA and Olive View-UCLA (LA County hospitals), Cedars-Sinai, Lundquist, VA centres are not related. IPAM: discovery-only host, no OpenAlex id.

Hosts (14, 0 inconsistent): use = none for www.cs/www.ee/www.mae/www.bioeng.ucla.edu and www.library.ucla.edu (robots name ClaudeBot / anthropic-ai with Disallow: /);
wayback-only for escholarship.org (robots 403) and www.stat.ucla.edu (robots unreachable, TLS chain error); live for samueli, registrar, catalog.registrar, math, compmed, seis, ipam.
Affiliation regex: 22 must_match / 22 must_not_match cases pass (`school_config.py --check`).

Jobs: snapshot-ext filter array 32704959 (task 13 failed on node011, /tmp full) retried as 32705486 (COMPLETED); merge 32705525 COMPLETED (the pipeline's own merge 32704960 was
cancelled with its dependency never satisfiable). OA_DATE 2026-10-14, no API credits. DBLP affiliated pass (`dblp_affiliated.py ucla --pubs`): 701 persons.
`atlas stage-gate ucla 0`: pass, 14 hosts, 531,675 snapshot works.

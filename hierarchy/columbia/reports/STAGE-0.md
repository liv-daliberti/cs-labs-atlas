# Columbia University: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

12 consistent charter hosts; 434,402 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Columbia University (columbia), stage 0: charter and config

Date: 2026-12-02. Branch `agent/columbia-onboard` (not landed). Status stays `onboarding`. Scope: owner decision D-0099 (NYU/UCSD default: main campus, medicine via the CS-related rule, hospitals related and regex-only).

## Scope decisions applied (coordinator accepted 2026-12-02)
- Kept: Columbia University I78577930 and its lineage child Lamont-Doherty Earth Observatory I152304114 (discovery only; a Lamont person enters only through the CS-related rule). Nevis Laboratories has no OpenAlex id (regex names it; its host is `none`, robots names AI agents).
- Excluded lineage children: Goddard Institute for Space Studies I116578957 (NASA), Chan Zuckerberg Biohub New York I4396570641, Global CMT Project I4405260999. Barnard College I98540497 excluded id; Teachers College has no id and is refused by the regex (lookbehinds, a lookahead for DBLP-style "Columbia University, Teachers College") plus `excluded_regex`.
- Related, regex-only: Columbia University Irving Medical Center I2799503643, NewYork-Presbyterian Hospital I1340179700, ICAP Global Health I4387154024.
- Departments: CS (full). Affiliated discovery units (UCSD precedent): Electrical Engineering, IEOR, Statistics, Data Science Institute.
- Columbia Global Centers abroad: out (excluded host and excluded_regex).

## Ids
OpenAlex I78577930, ROR 00hj8s172 (snapshot id; relationships read from api.ror.org/v2, no key). Lineage = itself + 5 children (above).

## Checks
- `school_config.py --check columbia`: ok (30 must_match, 38 must_not_match cases).
- `school_hosts.py columbia`: 12 hosts, 0 inconsistent. The CS, EE, IEOR, Statistics, Data Science Institute, engineering and www.columbia.edu probes read as "challenge", so those hosts are `wayback-only`. NOTE: for www.cs.columbia.edu the trigger is a `recaptcha/api.js` script include on an otherwise normal WordPress page (school_web.CHALLENGE's recaptcha-API alternative), a likely false positive; Wayback-only is conservative and enough for stage 1. nevis and academiccommons: robots name AI agents, `none`. ldeo: robots unreachable, `wayback-only`.
- DBLP regex check: `dblp_affiliated.py columbia --pubs` (Slurm 32702204, 620 persons). 146 distinct matching affiliation strings; the only ones the regex wrongly accepted were two "Columbia University, Teachers College" strings, now refused (must_not_match cases added).
- Snapshot extension: first attempts failed on node010 and node013 (`/tmp` full: "No space left on device" in the code-snapshot extract). Final: filter 32702405 tasks 0-7 and 11 plus 32702870 tasks 8-10 and 12-15 (all COMPLETED), merge 32702871 COMPLETED; manifest works 473,137, work_inst 564,414, no OpenAlex credits. Cancelled/failed: 32702167, 32702168, 32702406.
- `atlas stage-gate columbia 0`: **pass** (12 hosts, 434,402 snapshot works).

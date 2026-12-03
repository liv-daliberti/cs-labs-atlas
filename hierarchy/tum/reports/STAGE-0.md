# Technical University of Munich: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

19 consistent charter hosts; 274,620 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Technical University of Munich (tum), stage 0: charter and config

Date: 2026-12-02. Branch `tum-onboard` worktree (not landed). Status stays `onboarding`. Scope: owner decisions D-0099 (default scope) and D-0103 (domestic campuses in; TUM Asia out).

## Scope decisions applied
- Ids: OpenAlex I62916508, ROR 02kkvpp62 (verified on the snapshot and the live ROR API). Related, regex-only: TUM Klinikum rechts der Isar I2802619606, Deutsches Herzzentrum Muenchen I4210148371. Kept children: Else Kroener Fresenius Zentrum I4405279875, Hochschule fuer Politik Muenchen I4405265300.
- **Excluded and flagged (joint or separate institutions, coordinator decision 2026-12-02):** MCML I4403386549 (LMU-TUM), SyNergy I4210113080, CIPSM I189554337, CALA I4210137376, IBMI I4387155950. Max Planck institutes, Helmholtz Munich, LMU, fortiss are excluded hosts and regex rejects. Their people enter only through the affiliation regex when the paper names TUM.
- Departments: INF (full, Fakultaet fuer Informatik then CS department of the School of CIT), CIT (school-wide professor lists from 2022-12, affiliated), ECE and MATH (affiliated). Computer Engineering belongs to ECE. Affiliated units ED, NAT, MED, LIFE, MGT, SOT and centres MIRMI, MDSI, IAS.

## Checks
- `school_config.py --check tum`: ok (33 must_match, 38 must_not_match cases).
- `school_hosts.py tum`: 19 hosts, 0 inconsistent (unit hosts probed at their final redirect URLs; campus.tum.de robots `Disallow: /` so `none`; www.in.tum.de and www.ei.tum.de `wayback-only`).
- DBLP regex check: `dblp_affiliated.py tum --pubs` (Slurm 32705267, 1142 persons).
- Snapshot extension: filter array 32705236 (task 12 failed with a full disk on node011; re-run alone as 32705712, merge 32705728 after the first merge 32705237 was cancelled), all COMPLETED; no OpenAlex credits.
- `atlas stage-gate tum 0`: **pass** (19 hosts, 274,620 snapshot works).

## Open for the owner
Joint LMU-TUM and Helmholtz-TUM units stay excluded (recommended). Reviewed files exist only on the branch until it lands.

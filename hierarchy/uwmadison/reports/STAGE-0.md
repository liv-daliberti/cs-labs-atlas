# University of Wisconsin-Madison: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

16 consistent charter hosts; 393,100 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# UW-Madison stage 0 (2026-12-02)

Scope: D-0099 (Madison campus only; SMPH via the CS-related rule; UW Health related/regex-only; Morgridge and WARF excluded).

- Charter: `schools/uwmadison.toml` (commits 7f87f616a, 4fecb3e4a). `school_config --check` ok; `school_hosts` 14 hosts, 0 inconsistent
  (engineering.wisc.edu, stat.wisc.edu, ischool.wisc.edu, www.math.wisc.edu, econ.wisc.edu answered a challenge or HTTP 202 to the probe: wayback-only).
- OpenAlex: kept I135310074 and child SSEC I4405263787; related (regex-only) I2799905417, I4210132596, I4210103341, I4210139783; excluded the lineage
  children Morgridge I29680605, CIMSS I4405264324, WEMPEC I4405282341, WGNHS I4403928430, NTL-LTER I4387155894 (the last four chosen conservatively).
- DBLP dump: 552 affiliated persons (`tools/dblp_affiliated.py uwmadison --pubs`). The notes "University of Wisconsin, USA" (31) and "University of
  Wisconsin" (4) do not name Madison and do not match the regex; spelling variants "University Wisconsin-Madison" and "Wisconsin University, Madison" do.
- Snapshot extension (OA_DATE=2026-10-14): filter array 32691385 (task 11 failed `database or disk is full` on node007 local /tmp after 46 min),
  task 11 rerun as 32693561 (excluding node007), merge 32693568 (393,254 works). Never-satisfied original merge 32691386 cancelled.
- `bin/atlas stage-gate uwmadison 0`: PASS (14 hosts, 393,100 snapshot works).

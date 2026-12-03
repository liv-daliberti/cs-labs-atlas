# Max Planck Society: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

6 consistent charter hosts; 11,129 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Max Planck Society, computing institutes (mpg), stage 0: charter and config

Date: 2026-12-02. Branch `agent/mpg-onboard` (not landed). Status stays `onboarding`. Scope: owner decision D-0099 (four computing Max Planck Institutes only).

## Scope decisions applied
- The "school" is MPI for Informatics I4210109712 (Saarbruecken), MPI for Software Systems I4210121786 (Saarbruecken + Kaiserslautern), MPI for Intelligent Systems I4210135521 (Tuebingen + Stuttgart), MPI for Security and Privacy I4210096592 (Bochum). Each is a department; their directors and research-group leaders are the listed faculty-equivalents.
- Max Planck Society I149899117 is in the lineage array of every MPI: it is in neither `openalex` nor `openalex_excluded` (as an id it pulls in ~80 institutes, as an exclusion it drops all four institutes' works).
- Excluded child: Tuebingen AI Center I4401726832 (joint unit with the University of Tuebingen; per-affiliation exclusion). Kept child: the shared MPI-IS / Solid State Research library I4210099286.
- Saarland University, University of Tuebingen / Stuttgart, Ruhr-Universitaet Bochum, CISPA, ELLIS/IMPRS/Max Planck Schools, Saarland Informatics Campus: not swept and in `excluded_hosts` / `excluded_regex` where they have a name.
- No related ids. MPI for Biological Cybernetics I4210112925 (ended predecessor of MPI-IS Tuebingen) is not swept (owner question).

## Checks
- `school_config.py --check mpg`: ok (30 must_match, 33 must_not_match).
- `school_hosts.py mpg`: 4 hosts, 0 inconsistent. is.mpg.de = `none` (robots names ClaudeBot / anthropic-ai with `Disallow: /`, plus a bot-challenge page); www.mpi-sp.org = `wayback-only` (live requests return 406 on every page); www.mpi-inf.mpg.de and www.mpi-sws.org live, robots allowed.
- `dblp_affiliated.py mpg --pubs`: 408 persons (376 by note, 30 note + URL, 2 URL only).
- Snapshot extension (OA_DATE 2026-10-14): first filter array 32698421 failed on node010 (full /tmp); second 32698705 (+ merge 32698706): 8 of 16 tasks failed on node010 (`tar: No space left on device`); resubmitted tasks 32699443 failed on node013 (same cause), then 32701337 (excluding node010/013) with merge 32701338. Filter 32701337 (8 tasks) and merge 32701338 COMPLETED. `ext-mpg.manifest.json`: 25,468 works, 6,519 authors. Tuebingen AI Center: 100 works, all also carry MPI-IS (excluded per affiliation only).
- `atlas stage-gate mpg 0`: **pass** (4 hosts, 11,129 snapshot works in the window).

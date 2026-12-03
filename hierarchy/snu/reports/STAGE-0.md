# Seoul National University: stage 0 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

6 consistent charter hosts; 290,817 snapshot institution-work records. The shared discovery extension is `ext-stage01-1203.sqlite`, filter array 32713959 and merge 32713960 (COMPLETED 0:0). Existing school extensions remain intact. Discovery records do not admit a PI or override related/excluded institution rules.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# Seoul National University onboarding, stage 0 - 2026-12-02

Registered as `snu` (Seoul National University), status `onboarding`, order 1001 (provisional). Scope D-0099 (owner 2026-12-02): the Gwanak (main) campus; SNU Hospital and Bundang Hospital are related, regex-only; the College of Medicine counts only via the CS-related rule. No PI, student, paper or website coverage is claimed.

## OpenAlex ids (verified in the local snapshot: `oa_institutions.py search 'Seoul National University' --country KR`, `lineage I139264467`)
- Lineage: I139264467 Seoul National University (ROR 04h9pn542), no parent. The colleges, the Graduate School of Data Science and the Interdisciplinary Program in AI have no OpenAlex institution of their own.
- Related, regex-only (10): every hospital or hospital unit in the lineage (SNU Hospital I2802835388, Bundang I2803058125, Cancer I4405261737, Dental I4210158657, Gwanak Dental I4405260036, Children's I4210104532, SNUH ICMIT I4405259007, SNUH Biomedical Research Institute I4405258583, SMG-SNU Boramae I4210100437) plus the Advanced Institute of Convergence Technology I4210120602 (held related pending the owner).
- `openalex_excluded` is empty on purpose (first-wave lesson a): the hospitals' lineage holds the parent I139264467, so an excluded hospital id would strip the parent from authorships that cite it. `gate_related` strips the SNU lineage from a related-only authorship unless its raw string matches the regex.
- Look-alikes never swept: Seoul National University of Science and Technology I118373667, Seoul National University of Education I158743462 (the regex rejects both, English and Hangul).

## Charter
`school_config.py --check snu`: ok. 22 must_match and 24 must_not_match cases (SeoulTech, SNUE, KAIST, Yonsei, Korea Univ., Pusan/Incheon National, Seoul Metropolitan Government, look-alike domains). DBLP pass (job 32697577, 5 min): 450 persons, all matched through notes naming Seoul National University or snu.ac.kr URLs; SeoulTech and other schools appear only as a person's other note. Korean identity rules as KAIST (D-0064): names only propose, common surnames bind on an identifier.
Computing departments: CSE, ECE, GSDS, AIP. Hosts: cse, ece, gsds, gsai, s-space (live), ee.snu.ac.kr (wayback-only: the live host times out from this network).

## Host gate
`school_hosts.py snu`: 6 hosts, 0 inconsistent (first run: gsds probe returned a transient http -1; rerun clean). No host names ClaudeBot / anthropic-ai. `ai.snu.ac.kr` disallows all agents and is not used.

## Snapshot extension (no API credits)
`OA_DATE=2026-10-14 atlas pipeline snapshot-ext SCHOOLS=snu --from-worktree`: filter array 32697571 (tasks 0-4, 11, 13 finished in 30-36 min; 5-10, 12, 14, 15 failed in 3 s on node013). Resubmitted those nine tasks excluding node013 (32697864, all finished) and a merge 32697874 with `--dependency=afterok:32697864,afterany:32697571` (the original merge 32697572 was cancelled: its afterok on the whole array could not be met).

## Gate
`atlas stage-gate snu 0`: pass, 6 hosts, snapshot_works 290817. `--traps`: one finding (the lab-page capture store does not exist yet; belongs to stage 3, as for KAIST).

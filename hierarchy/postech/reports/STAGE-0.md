# POSTECH stage 0 (2026-12-09, D-0135 owner addition)

Charter: `schools/postech.toml`. Roster check: POSTECH has no row in `docs/cohort/gras-2025-cse-roster.tsv`; row added to `docs/cohort/owner-additions.tsv` (D-0135); `tests/test_cohort_roster.py` passes.

## OpenAlex ids (local snapshot only, no API calls)
| id | name | placement |
| --- | --- | --- |
| I123900574 | Pohang University of Science and Technology | primary (first) |
| I4387152139 | Pohang Accelerator Laboratory | in: POSTECH-run facility, lineage holds POSTECH |
| I4210148695 | Korea Foundation for Max Planck POSTECH | excluded: separate nonprofit, lineage = Korean ministries only |
| I4387153779 | Max-Planck-POSTECH Center for Complex Phase Material | excluded: joint centre, no lineage; no mpg lineage (mpg charter unaffected, none of these ids is in any other charter) |
| I4210093431 | RIST (POSCO-funded) | excluded: separate institute |
| I113825674 | Handong Global University | excluded: different Pohang university |
| I4387152098, I2801339556 | Ministry of Science and ICT, Government of Korea | PAL parents: unlisted, unswept, never excluded |
| I4210104335 | Institute for Basic Science | unlisted, unexcluded (centres also at KAIST, an atlas school); regex only |

## Computing
Full: CSE, Graduate School of Artificial Intelligence (SNU precedent for its AI program). Affiliated: Electrical Engineering, Convergence IT Engineering, Semiconductor Engineering. No POSTECH Graduate School of Data Science was found; none listed. No listing URLs or captures (stage 1).

## Hosts
See `tools/school_hosts.py postech` output: csed and cite `wayback-only` (robots.txt unreachable from this network), ai and ee live, www.postech.ac.kr dropped (its pages answer 302/303 redirects the probe does not follow). Thesis repository: not verified, `kind = "none"`.

## Owner questions
1. Semiconductor Engineering unit name and the CITE/SEMI site hosts are unverified (Wayback CDX answered 503 during this run); stage 1 should confirm.
2. Whether a POSTECH-hosted IBS centre's papers count: held at regex-only (raw string must name POSTECH).

# University of Waterloo onboarding, stage 1 (in progress) - 2026-12-02

Status: eras, formats and charter slots are done and committed; the Wayback captures are running as a Slurm chain and had not finished when this report was written. `listing_rows.py` and `stage-gate uwaterloo 1` are still to run.

## URL eras (exact-URL CDX, 2026-12-02; half-years with a 200 capture)
| Dept | Era URL | Captures | Half-years |
| --- | --- | --- | --- |
| CS | cs.uwaterloo.ca/about/people/faculty (Drupal 7, all contacts on one page) | 3, 2016-09..2019-08 | 2016H2 2017H2 2019H2 |
| CS | cs.uwaterloo.ca/about/people (same cards, no group) | 31, 2017-07..2024-07 | 2017H2 2019H2 2020H2 2021-2024 H1H2 |
| CS | uwaterloo.ca/computer-science/contacts (Drupal 10, one page, 242 faculty/adjunct/lecturer cards live) | 8, 2024-11..2026-06 | 2024H2 2025H1H2 2026H1 |
| ECE | .../electrical-computer-engineering/people-profiles (partial, profiled people only) | 10, 2016-03..2023-04 | 2016H1 2017H1 2019H1H2 2020H2 2021H2 2023H1 |
| ECE | .../contacts | 8, 2023-12..2026-08 | 2023H2 2024-2026 |
| C&O | people-profiles 3 captures (2016H1 2019H2 2021H1); contacts 8 (2024H1H2 2025H2 2026H1H2) | | |
| STAT | people-profiles 15 (2016-2023H1, no 2018/2019H1); contacts 12 (2023H2-2026H2) | | |
| SYDE | people-profiles 1 (2016H1); contacts 8 (2024-2026) | | |
| IQC | people-profiles 4 (2016H1 2017H1 2021H2); contacts 12 (2024-2026) | | |
| AMATH | people-profiles 9 (2019H2-2023H2); /contacts has no capture | | |
| CPI | about/people/researchers 12 (2022H1-2026H2) | | |

Formats (tools/listing_formats.py, fixtures in tests/test_uwaterloo_listing_formats.py): `uwaterloo_cs_staff_contact`, `uwaterloo_cs_contacts_list` (checked on a 2017-07-27 capture: 170 rows), `uwaterloo_people_profiles` (ECE 2017-01 sample: 126 rows), `uwaterloo_contacts_cards`. Every page is one unpaged list (`is_paged` false). Staff, postdocs, visitors, lab instructors and coordinators are dropped in the format; titles are the printed ones.

## Known gaps (no waiver; years stay open)
- CS 2018 (both halves), 2016H1 and 2017H1: neither /about/people nor /about/people/faculty has a 2018 capture; the 2018 homepage links were not read (the shared Wayback slot allows about one fetch per 5 minutes). To do: read a 2018 cs.uwaterloo.ca homepage capture for another URL; record in `listing_gaps`.
- ECE/C&O/STAT/SYDE/IQC before 2023-24 only have the partial 'people-profiles' view (profiled people), so those department-years are partial; STAT 2018 and C&O 2016-2018 have no capture.

## Captures
`listings/scripts/run_school.sh uwaterloo 8` as 59-minute links: 32703461 32703462 32703463 32703464 32703465 32703466 32703467 (afterany chain; script scratch/onboard-1202/uwaterloo-captures.sbatch, logs scratch/onboard-1202/uwaterloo-captures-<id>.out). Rate observed: about one capture per 5 minutes under the shared Wayback slot, so the chain will not cover all ~70 slot-halves; resubmit links until `plan_fetch.py uwaterloo --check` passes.

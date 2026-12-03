# University of Waterloo: stage 1 PASS

Verified 2026-12-03T12:42:34.532573-05:00, code `0f0b354b9ea65274b56bcac03595139e0d52bb02`. Stage 0 and stage 1 both pass with zero blocking items; status remains `onboarding`. Scope is D-0099 and the existing school-specific owner decisions.

6 departments have roster evidence. Parsed roster observations: 7,590; distinct printed names: 1,025. These are source observations, not admitted PI counts. 24 partial/uncovered department-years remain open under the 2026-11-17 correctness gate. No historical appointment or complete year is inferred from a current roster.

| Department | Roster evidence | Partial/uncovered years still open |
| --- | --- | --- |
| CS | yes | 2018 |
| ECE | yes | 2018, 2022 |
| CO | yes | 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 |
| STAT | yes | 2018 |
| SYDE | yes | 2017, 2018, 2019, 2020, 2021, 2022, 2023 |
| IQC | yes | 2018, 2019, 2020, 2022, 2023 |

Reviewed manifests: the existing archived roster pipeline.

All current receipts retain actual capture dates, original hashes and literal role quotes. Rendered rosters retain both the raw HTTP-200 original and settled DOM.

Exact gate results, all open-year reasons and source hashes are in `reports/schools/easy-wins-20261126/onboarding-snapshot.json`. Stages 2–9 were not advanced by this continuation.

## Earlier source notes (retained as history)

<!-- retained-before-cohort-closeout-20261203 -->

# University of Waterloo onboarding, stage 1 - 2026-12-03

Status: 66 usable half-year captures (CS 15, ECE 14, CO 5, STAT 18, SYDE 6, IQC 8; 3 CO profile pages stay unusable at 3 entries); `plan_fetch --check` 0 unplanned; `listing_rows.py uwaterloo`: 7,590 rows (CO 68, CS 384, ECE 281, IQC 86, STAT 159, SYDE 125 people); `atlas stage-gate uwaterloo 1`: PASS (6 departments, 24 reviewed gap years, no waiver).

Second-pass fix (coordinator report): every 2023-26 capture was stored `unusable` because slots that share a name use ONE format name and the first era's format (`uwaterloo_people_profiles`, `uwaterloo_cs_staff_contact`) was applied to the Drupal 10 contacts pages. Fix: dispatch format `uwaterloo_any` (tries contacts-cards, staff-contact, contacts-list, people-profiles) on every era, `replan.py` for the six slots, re-extraction chain 32706712-32706714 (the stored captures were re-read, no refetch; link 1 completed the plan). The four era functions keep their fixtures; a dispatch test was added.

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

## Known gaps (no waiver; `listing_gaps` in the charter, 24 department-years, all with their searches)
- CS 2018: no 200 capture of cs.uwaterloo.ca/about/people, /about/people/faculty (3 captures, none in 2018), cs.uwaterloo.ca/contacts (2024+), /faculty-staff/contacts or /about/people-profiles. 2016H1, 2017H1, 2019H1 and 2020H1 are only the other half-year of a covered year.
- CO 2016-2023: the pre-2024 roster pages (/about/people/faculty, /postdoctorals-visitors, /cross-appointed-adjunct, /people, math.uwaterloo.ca variants, /contacts-faculty) have no archived 200 capture; the people-profiles view and its category/38 'Faculty profiles' page list 3 profiled faculty; /our-people (15 captures) is a navigation page. The roster source is the contacts view from 2024H1 (57-60 people).
- SYDE 2017-2023 (one 2016H1 profiles capture, contacts from 2024H1), IQC 2018-2020, 2022-2023, ECE 2018 and 2022, STAT 2018: no other roster URL archived (CDX exact-URL searches 2026-12-02/03). Pre-2023 ECE/C&O/STAT/SYDE/IQC rows are the partial people-profiles view (profiled people only).
- Departments other than CS are `coverage = "affiliated"`: their listing rows are discovery sources for stage 2, not complete rosters.

## Captures and jobs
Chain 1: 32703461-32703467 (59-minute afterany links of `listings/scripts/run_school.sh uwaterloo 8`, script scratch/onboard-1202/uwaterloo-captures.sbatch, nodes 302/010/011/013 excluded from link 32706712 on). Chain 2 (re-extraction): 32706712 32706713 32706714.

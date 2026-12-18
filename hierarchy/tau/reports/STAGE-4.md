# Tel Aviv University stage 4 residue (D-0187), department-first, 2026-12-18 (TAU-S4RES3-1218)

Start: gate 4 open 11, all UNRESOLVED gap years (EE: Amrani, Applebaum, Avidan 2023; Mendlovic, Patt-Shamir, Shavitt, Shayevitz, Tamo, Wool, Yeredor
2023-2025; Dubovi 2025). End: open 0 (gate4_wt.py on this branch). Nothing is bridged, interpolated or marked searched_no_source.

## Why they were open
The stage-1 plan reads the School of Electrical Engineering "Our-Team?letter=All" slot only. Wayback holds no 200 capture of it (or of its
`?page=1&letter=All` second page) for 2023, and the 2024-2025 mementos hold only the first page (Amrani, Applebaum, Avidan). The earlier per-PI
`deep` run failed on the stored profile mementos too: the profile heading prints "Prof. David[David] Mendlovic", whose bracket artifact defeats its name match.

## Round 1, department level
CDX through the kit (one Wayback stream, 2023-2025, collapsed by URL) of the prefixes en-engineering.tau.ac.il/School-of-Electrical-Engineering (142 URLs)
and engineering.tau.ac.il/School-of-Electrical-Engineering (32 URLs). The staff pages found: Our-Team (+?page=1/2), main/acstafflist ("Academic Staff", 55-57 names),
main/engacstaff (script-rendered, no names), Hebrew acelect-staff / all-staff / staff (not needed).
The "Academic Staff" list, mementos 2023-01-06 (sha 052a3afe), 2024-02-04 (aeda4071) and 2025-01-10 (540a669b), prints all ten EE PIs as "Prof. <name>"
under the breadcrumb "School of Electrical Engineering > ... > Academic Staff". One capture per year closes the department-year for every PI.
(Further mementos of the same page, 2023-03-29, 2023-10-03, 2024-04-24, 2025-02-14, 2025-07-08, name the same ten and were not cited.)

## Closures
| PI-years | year | source kind | source |
|---|---|---|---|
| 10 PIs (3 + 7) | 2023 | department_page_same_year | EE Academic Staff list memento 2023-01-06 |
| 7 PIs | 2024 | department_page_same_year | memento 2024-02-04 |
| 7 PIs | 2025 | department_page_same_year | memento 2025-01-10 |
| Dubovi | 2025 | official_profile_same_year | cris.tau.ac.il own profile memento 2025-01-18 (sha 7e23ad32): "Senior Lecturer, Faculty of Medicine, Department of Nursing sciences", the same department as her 2024 and 2026 listings; Senior Lecturer is a ladder grade (D-0196) |

Each item (url, sha256, verbatim quote, observed, kind, proves_years) is in census-overrides-school.json `gap_year_evidence`; `gap_ladder` logs the step.
`unproven_years` and `why_unproven` were removed. Quotes carry no contact details.

## Round 2
Not needed. Dubovi's stored 2025-01-18 memento prints a third-party ORCID link beside the profile; it is not quoted and orcid.org was not contacted.

# UT Austin: stage 3 and student coverage (2026-11-30 to 2026-12-01)

The owner authorized this continuation on 2026-11-30. Codex began it on `agent/utaustin-resume-1130`, and Claude (`claude-utaustin-finish-1201`, queue task T823) finished it on 2026-12-01.

## Result on main (package rebuilt at 10531003)

| measure | before (table of 2026-11-30) | after |
| --- | --- | --- |
| PIs with at least one student | 4 of 275 (1.5%) | 207 of 275 (75.3%) |
| student rows / student-paper links | — | 2,136 / 5,113 |
| zero-student PIs with a reviewed reason | — | 68 (`lab-coverage-reasons.json`) |
| lab homes and websites resolved | 0 / 275 | 275 / 275 |
| gates passing | 0–2, 4–5, 8 | 0–5, 8 |
| gate 3 open items | 350 | 0 |

Lab papers were unchanged (8,598 PI-paper records), and the rebuild flagged no regression swings.

## Student sources, by batch

1. **Codex, labs 1–100.** These were independently source-approved, and the receipts are in this directory.
2. **Codex's third25 proposal (25 labs, 218 rows).** Its literal bindings had passed. Claude reviewed it semantically, independently of the author (`third25-semantic-review.json`), with 0 failures.
3. **Claude workers, 77 labs (742 rows).** Six research workers ran, plus a second pass over weak results. Every quote is verbatim in a capture stored in the school's `labpage-audit-captures.sqlite` (1,210 captures merged), and roles are student-only.
   - A seeded 50-row independent audit passed 48 of 50 (`students-pass1-audit-*.json`).
   - Both failures were fixed as classes: undated alumni lists for Misra and Huff were removed.
   - The combined proposal is `students-pass1-2-combined-proposal.json`.
4. **Pass 3 (`students-pass3-proposal.json`).** Ballard's students, plus stronger reasons for 11 CS PIs.
5. **Undated "advised by" rows (79) recorded as `membership`.** The builder holds advising relations that have no 2016–2026 year, and this was hiding 11 labs.

## The 68 zero-student PIs

| reason code | PIs |
| --- | --- |
| `sources_exhausted` (each lists the sources tried) | 47 |
| `emeritus_no_listed_students` | 9 |
| `students_graduated_before_window` | 5 |
| `new_hire_no_students_yet` | 4 |
| `no_advising_role` | 2 |
| `research_only_appointment` | 1 |

Sources that could close more of these, but were not usable under the current rules:

- **Texas ScholarWorks.** Its supervisor metadata is behind a CloudFront block, and its item pages have no Wayback copies.
- **McCombs faculty vita hosts.** The 12 IROM/business PIs' vitas sit on hosts that do not resolve or answer.
- **Robots-disallowed lab sites.** Nagy and Hanasusanto, for example.

## Stage 3 on main

Gate 3 passes against the audited home projection: `home-departments.json` sha256 6975dd47…, which is bound in `home-projection-binding.json`. That projection was installed from the private build, because a fresh regeneration cannot reproduce Swartzlander's superseded-home history.

## Still open

- **Gate 6:** the formal student audit draw, the recall check and lab-page acceptance.
- **Gate 7:** 1 paper and 4 links unexplained.
- **Gate 9:** the accuracy sample.

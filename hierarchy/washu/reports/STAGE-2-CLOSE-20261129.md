# WashU Stage 2: closing pass (2026-11-29)

- Coordinator: `claude-seu-stage2-20261128`
- Worker: `claude-washu-stage2-worker-20261129`
- Queue task: `WASHU-STAGE2-CLOSE-1129`
- Branch: `agent/washu-stage2-1129`

Gates 0, 1 and 2 pass with 0 open items. When this pass started, gate 2 had 94 open items: 93 `pending_source_coverage` rows that predated the 11-17 exclusion ruling, and an exclusion audit that had never been drawn.

## Decisions

Each of the 93 pending candidates was researched one person at a time. Every evidence quote is bound to the cached page bytes by sha256, under `scratch/washu-stage2-1129/cache/`, and was checked verbatim before it was written.

| Decision | Rows |
|---|---:|
| accepted (new PIs) | 3, then 4 after the audit fix |
| `faculty_not_computing` | 20, then 22 |
| `not_faculty_listed` (student/postdoc records) | 24 |
| `out_of_window` (faculty who left before 2016: Grimm, Weinberger, Kai Ye) | 3 |
| `research_or_other_rank` | 3 |
| `faculty_no_pi_evidence` (Sunny Lou) | 1 |
| `census_alias` (Swamidass) | 1 |
| `excluded_unresolved` | 38, then 35 |

The new PIs are all School of Medicine faculty, each with verified rank, own-lab and computing quotes:

| PI | Unit | Basis |
|---|---|---|
| Daniel S. Marcus | Radiology | XNAT, Neuroinformatics Research Group |
| Philip R. O. Payne | Institute for Informatics | |
| Hua Li | Radiation Oncology | 2016-2019, 2021-2025 |
| Aris Sotiras | Radiology | from the audit fix |

The charter gained `www.mir.wustl.edu` and `radonc.wustl.edu` as `wayback-only` hosts. Their live pages return 404 since the move from wustl.edu to washu.edu.

## Owner best-judgement calls (2026-11-29)

- **Not computing.** Computing serves a biomedical, neuroscience, business or social-work question in each of these cases:
  - Shuo Wang;
  - Van Essen;
  - Gary Stormo;
  - Dennis Zhang;
  - Song Yao;
  - Patrick Fowler;
  - Xiaowei Wang, an RNAi/miRNA lab with bioinformatics tools (`reason_code = borderline_computing_incidental`).
- **Held.**
  - Sunny Lou: no PhD-advising or own-lab evidence (D-0009).
  - Matthew Glasser: `research_or_other_rank`. No lab or advising evidence was found, and the sources disagree on his title.

## Exclusion audit

1. **First draw.** Seed `washu-close-20261129-59a8db58`, all 40 rows, reviewer `claude-washu-stage2-auditor-20261129`.
   - Result: 37 pass, 3 fail. The failures were Aris Sotiras and two DBLP records of Xiaowei Wang.
   - The original audit is kept as `reviewed/audit-excluded-draw1-20261129.json`.
   - More than two failures meant the class had to be reworked. Both people were decided from stored Wayback captures.
2. **Redraw.** Seed `washu-rework-20261129-0e09a7b2`, all 37 rows, a new reviewer `claude-washu-stage2-auditor2-20261129`.
   - Result: 37 pass, 0 fail.
   - Its evidence is thinner than the first review's. Its search quota ran out, the rows carry no primary URLs, and about 14 common-name rows pass on absence of evidence.
   - The same 37 rows had each passed the first reviewer's person-by-person check.

## Limits

- The 24 `not_faculty_listed` rows rest partly on thesis records in the stored `students.json` (name, plus a DBLP or adviser match).
- A re-run with better person-finding sources could resolve some of the 35 `excluded_unresolved` rows. None of these rows is a finding that the person is not faculty.

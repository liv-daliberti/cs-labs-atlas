# Harvard Stage 2: closing pass (2026-11-29)

- Coordinator: `claude-seu-stage2-20261128`
- Worker: `claude-harvard-stage2-worker-20261129`
- Queue task: `HARVARD-STAGE2-CLOSE-1129`
- Branch: `agent/harvard-stage2-1129`

Gate 2 passes with 0 open items. At the start of this pass it had 140 open rows:

- 134 `pending_source_coverage` rows, which predate the 11-17 exclusion ruling;
- 5 legacy excluded rows;
- 1 undecided candidate.

The exclusion audit had never been drawn.

## Decisions

The worker researched each of the 140 rows one person at a time.

- **Evidence binding.** Every quote is bound by sha256 to the cached bytes under `scratch/harvard-stage2-1129/cache/`, keyed `md5(url).html`, and was checked verbatim before it was written. 39 of 42 quotes verified.
- **Unverified rows.** A row whose only quote could not be verified was written as `excluded_unresolved` and not as the proposed finding. This applied to Nicola Toschi (proposed `research_or_other_rank`) and Ig Ibert Bittencourt (proposed `not_faculty_listed`).
- **Script.** The apply step is `scratch/harvard-stage2-1129/apply.py`.

| Decision | Rows |
|---|---:|
| `excluded_unresolved` | 113 (110 `no_source_covers_window`, 3 `identity_collision`: Chen Chen, Fan Zhang, Yuqian Chen) |
| `research_or_other_rank` (instructors, lecturers, fellows, staff scientists) | 16 |
| `not_faculty_listed` (postdoc or visiting records, faculty elsewhere) | 8 |
| `faculty_no_pi_evidence` (Koen Van Leemput, Janne Näppi: HMS Assistant Professors of Radiology with no own-lab or advising source) | 2 |
| `faculty_not_computing` (Hilary Finucane: statistical-genetics methods serving disease genetics) | 1 |
| accepted | 0 |

No new PIs. Every candidate with a readable Harvard profile in a computing area held a non-ladder rank (instructor, research fellow, junior fellow, lecturer) or held faculty rank elsewhere.

## Exclusion audit

| | |
|---|---|
| Seed | `hv-s2c-20261129` |
| Sample | 50 of 113 rows |
| Reviewer | `subagent-sonnet-independent-harvard-20261129`, a fresh agent independent of the worker |
| Result | 50 pass, 0 fail |

The first review pass was shallow, so it was sent back. The recorded verdicts carry a name-specific search and the best hit for every row.

Passes the reviewer flagged as doubtful:

- **Timothy G. Reese.** HMS Assistant Professor of Radiology. His work is MRI acquisition physics and no lab is named, so the PI basis and the computing test are not shown.
- **Bo Zhao.** "Junior faculty at HMS" before 2020, rank not stated. Not proven ladder.
- **Wenyu Song.** Instructor in Informatics on a dated page. Current rank unproven.

## Charter

- **Added as `wayback-only`.** Read only through the shared Wayback throttle:
  - `researchers.mgh.harvard.edu`
  - `avillach-lab.hms.harvard.edu`
  - `nac.spl.harvard.edu`
  - `pehlevan.seas.harvard.edu`
  - `people.math.harvard.edu`
  - `tech.seas.harvard.edu`
  - `vlsiarch.eecs.harvard.edu`
  - `www.iq.harvard.edu`
- **`dbmi.hms.harvard.edu` changed from `live` to `wayback-only`.** The probe of 2026-11-29 returned a challenge.
- **Not changed here.** `api.ror.org` (`use = "live"`) now reports robots disallowed. It is outside this task and is left for its owner.

## Owner questions

1. **Hilary Finucane** is an HMS Assistant Professor of Medicine with her own group developing "statistical and computational methods" for disease genetics. She is recorded as `faculty_not_computing`; the computing serves the biology. If statistical-genetics methods groups count as computing, she becomes accepted. The rank, group and method quotes are cached.
2. **Näppi and Van Leemput** are recorded as `faculty_no_pi_evidence`. They move to accepted only if a lab or advising source becomes readable.
3. **The 113 unresolved rows** are unresolved, never findings about the people. HMS hospital profiles (Catalyst, MGH) were largely unreadable, through JS rendering, certificate errors and the Wayback cooldown. A later pass could read them.

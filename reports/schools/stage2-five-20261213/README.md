# Five additional Stage 2 census reconciliations

Requested on 2026-12-13, following a fresh live count of 80 passes and 25 open gates across 105 universities. The selected schools are Peking University, USC, Stony Brook, Northwestern and MBZUAI. Each previously failed only the census source-observation partition check after newer roster observations arrived.

All five rebuilt private censuses pass Stages 0, 1 and 2. The original exclusion decisions, seeds, reviewers and signed audit files remain byte-identical. The existing 243 sampled verdicts remain valid; USC's and Northwestern's one failed sampled row each were already repaired in the original reviews. No new exclusion verdicts or gate waivers were introduced.

| School | Census faculty before | Rebuilt faculty | Composed PIs before | Composed PIs after | Existing sample |
|---|---:|---:|---:|---:|---:|
| Peking University | 177 | 181 | 179 | 182 | 50 |
| USC | 311 | 337 | 198 | 199 | 50 |
| Stony Brook | 220 | 281 | 126 | 126 | 50 |
| Northwestern | 193 | 193 | 130 | 130 | 50 |
| MBZUAI | 135 | 135 | 109 | 109 | 43 |

Peking's 92 new observations are linked only through uniquely unchanged source-owned person URLs; the native builder rechecks every saved source hash and literal heading. Three newly observed assistant professors are PIs, while the assistant researcher remains a non-PI. Stony Brook's 13 false faculty entries, spanning six original bulletin PDFs, were a continuation of Amir H. Goldan's research interests. Their exact rejection receipts and raw originals remain available. Every other source entry is conserved.

USC's four expanded source names keep the established canonical names and collection identifiers. Each belongs to a unique native group retaining every original literal source observation. No prior faculty or composed PI is lost. Existing collection people, works, links, units and all other fields are conserved; only newly observed faculty person records are appended.

The independent reviewer `codex-stage2-five-independent-1213` verified the original audit fingerprints, source corrections, native census changes and collection conservation. [Independent signoff](independent-independent.json), [source checks](independent-source-spotchecks.json), [Peking bindings](pku-source-row-repairs.json), [Stony Brook rejection review](independent-stonybrook-non-person-independent-review.json) and per-school replay receipts retain the evidence.

`prepare.py` freezes the actual current reviewed inputs in a private overlay. `replay.sbatch` runs committed native code on Slurm. `promote.py` refuses concurrent input/output changes, requires the independent signature and landed source repairs, backs up every changed live output, and rolls outputs back if any live Stage 0–2 gate fails. It preserves current collection contents and writes only Stage 2 gate records. The final live promotion and all-school recount receipts are saved alongside this report when completed.

Stage 1 passing still does not certify complete historical roster coverage. Existing open and partial department-years are retained.

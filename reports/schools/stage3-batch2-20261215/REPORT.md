# Five-school Stage 3 verification and table reconciliation

Current native gates 0–3 pass with zero open items for Cornell, WashU, Cambridge, Penn and Oxford. Their source repairs were already present; this batch verifies those existing decisions and records their completion in the overview. It does not claim to have authored new faculty or website source decisions.

| School | Native PIs | Stage 3 inventory resolved | Gates 0–3 |
| --- | ---: | ---: | --- |
| Cornell | 239 | 239 / 239 | pass |
| WashU | 74 | 74 / 74 | pass |
| Cambridge | 182 | 182 / 182 | pass |
| Penn | 156 | 156 / 156 | pass |
| Oxford | 177 | 177 / 177 | pass |
| **Total** | **828** | **828 / 828** | **all pass** |

The table now reports **Stage 3: 36 / 105; 69 remaining**. It incorporates these five and the nine recent completions missing from the prior 22-school table: UMD, UC San Diego, Technion, NYU, KAIST, CUHK, Utah, George Mason and Boston University. Boston University's native count is now correctly shown as 177, with 177 / 177 resolved at Stage 3.

Read-only Slurm verification job **32946363** completed successfully against pinned code `2f03b8e9dd828c8f8df8716de3c9cae1046a0b8f`. It evaluated gates 0–9 and recounted PI, student and paper coverage for exactly these 14 schools. Every measured input hash was unchanged during the read and rechecked before the table update. Stage 3 reports were refreshed from these exact native results; faculty, homes, websites, students and paper inputs were not changed.

The original independent homes and website audits remain valid for Cornell, WashU, Cambridge and Penn: eight seeded samples of 50, with no current audit findings. Earlier failed rows and their fixes remain in the original audit records. Oxford is a previously released school; its native gate does not retroactively enforce the later seeded-audit requirement, and it has no recorded homes or website sample. This verification does not invent or certify an Oxford independent sample.

The update preserves all other 91 school observations apart from their derived rank, every displayed Stage 11 code-search observation, and the existing Stage 12 disclosure section byte for byte. Dated copy observations are retained, with stale inventories explicitly marked; this batch did not recount or certify paper copies. The prior measurement notes remain historical checkpoints.

The report files were added on `agent/stage3-batch2-1215`. The shared table files already contained other sessions' uncommitted changes. The guarded update preserves those changes; they remain uncommitted rather than being included in this report's commit.

Evidence: [native gates, audits and input hashes](native-verification.json), [guarded table update receipt](scoped-update-receipt.json), [reproducible preview/update script](update_table.py).

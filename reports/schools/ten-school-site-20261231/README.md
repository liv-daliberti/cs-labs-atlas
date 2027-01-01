**Result:** Nine school snapshots pass Stages 0–6. Rice's fresh source review and a narrow parser correction are ready; safe integration and publication are blocked by the shared queue's remote NFS lock.

**Landed:** Nothing to shared research main. Local branch `website/ten-school-site-20261231`: `df93c63bc` (read-only observer), `6023be16a` (strict ten-school input assembler). Parser correction remains an isolated reviewed patch.

**Numbers:**

| Check | Result |
|---|---:|
| Canonical school observations passing all seven gates, no waivers | 9 |
| All-school Stage 6 scan | 105 |
| Rice fresh sample / literal names | 30 / 559 |
| Rice R1 / U / R2 / X with reviewed parser | .920 / .567 / .566 / .107 |
| Parser tests / additional independent source controls | 249 / 30 |
| Existing version 94 live checks | 122 passed |

Nine verified schools: EPFL, Johns Hopkins, Cambridge, Toronto, Brown, Northwestern, TU Wien, UC Santa Cruz, POSTECH.

**Owner decisions:** Q-0395 in the central coordination register requests the approved NFS lock recovery route. No scientific threshold waiver is requested.

**Caveats:**

- `.queue.lock` reports a whole-file WRITE conflict with PID0 on the NFS server; no local granted owner exists. Do not unlink it, change mounts, or bypass coordination. Only this task's verified stalled heartbeat was cancelled.
- Rice's private review is unsigned and unpromoted. A newer canonical blank draw by `claude-s3-all-1219` exists (03:15:43 UTC, seed531029219), with identical Stage 6 bindings; preserve it and coordinate the handoff. Do not overwrite or select samples for a favorable outcome.
- Yale and Harvard fresh reviews fail existing recall bars; Oxford retains scientific proof holds. No new website version, upload, canonical review, or scientific decision was published in this task.

**Files:** All scratch paths below are under `/n/fs/resemble/homogenizing-science/scratch/ten-school-site-20261231/`.

- `historical-cv-parser-fix/historical-cv-parser.patch` and `source-binding.json`: exact proposed parser SHA `8f0eff9570a45df965764d56a21a28c760190f56c5f5221e3f68eb0b8caf4ab3`.
- `harvard-independent-review/rice-parser-final-v3-independent-review.v1.json`: independent code/source controls.
- `rice-independent-review/final-source-co-review-ready-for-recording.v1.json`: actual independent source review, not a completion/deployment receipt.
- `yale-rice-preparation/rice-fresh30-filled-UNSIGNED.frozen.v2.json`: frozen worksheet SHA `0ae74486130174966c0767101fcb0edb1dd2ed520f79e40dd09558c9f2071077`.
- `provider-source/.sites-checkout` and `site-source-opening.json`: restored exact v94 baseline, locked dependencies, immutable release link; source credentials must be renewed in memory.
- Prior successful publication: `/n/fs/resemble/homogenizing-science/site-publication-20261229/PUBLICATION-HANDOFF.md`.

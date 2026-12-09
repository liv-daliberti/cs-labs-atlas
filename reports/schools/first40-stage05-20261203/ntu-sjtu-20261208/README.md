# NTU and SJTU final checkpoint integration

The final report merger is prepared. Completion credit awaits both canonical deliveries, strict passing gates 0–5 with empty finding and waiver fields, and a successful terminal progress measurement. Failed and timed-out attempts remain immutable; launching a replacement receives no completion credit.

NTU requires literal conservation of all admitted positive facts. SJTU additionally has a finite, independently signed reconciliation of five existing-policy date projections and five nonresearch exclusions (ten claim atoms and 42 edition identifier atoms). Its literal conservation field remains false. The checker replays the exact signed transitions, archives the complete prior observations, and rejects every unexplained loss. Root delivery verification and the report merger both repeat this check against the actual producer and applied receipt.

The accepted all-school progress snapshot already records **34/40** after WHU and SEU. The older cohort `status.json` and README record **32/40**. After both new deliveries are verified, `merge_progress.py` replaces only NTU and SJTU in the progress snapshot, then reconciles the cohort report using the accepted WHU/SEU receipts and the two new observations. Its expected result is **36/40**, leaving Michigan, HIT, KAIST and UESTC at their retained observation times.

The default command creates a separate reviewable bundle. It writes no school data. `--apply` installs only report artifacts after validation, preserving the other 38 raw progress rows, the other 36 cohort status rows, the onboarding snapshot, website publication evidence and the complete previous snapshots/README under `history/`. An existing installed final report is never overwritten.

Run the committed `refresh_progress.slurm` only after canonical delivery and root verification. Then, with the project interpreter and `CS_ATLAS_TOOLS` pointing to the integration checkout, run:

```bash
"$CS_ATLAS_PY" -I reports/schools/first40-stage05-20261203/ntu-sjtu-20261208/merge_progress.py \
  --measurement-root /path/to/completed/progress-JOB \
  --job JOB \
  --verification ntu=/path/to/root-canonical-verification.json \
  --verification sjtu=/path/to/root-canonical-verification.json \
  --output /path/to/new/report-bundle
```

Root `verify_delivery.py` receipts are accepted directly. An applied worker delivery receipt with named destination hashes is also accepted. Every delivered file is rehashed and must resolve through `atlas_paths.data` to the actual canonical destination. The two fresh progress rows must still match their recorded source signatures. Historical WHU/SEU source bodies are rehashed against their accepted measurement receipts, without changing their observation times or claiming a new recount.

Review `final-progress-receipt.json`, generated tables, the four reconciled cohort rows and retained history. Repeat with a new output directory and `--apply` only when the report bundle is ready to install. The integration receipt records actual counts, native delivery provenance, measurement hashes, terminal progress job, preserved rows and before/after report hashes. Stages 6 and later remain separate.

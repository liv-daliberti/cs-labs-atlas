# Princeton stages 0–6: initial diagnosis

Stages 0–5 currently pass with zero open gate items. Stage 6 has two existing requirements: the unaccepted 102-student proposal pool and a recall worksheet bound to an earlier native build. The finite proposal population spans 16 PIs and 23 saved source versions. Its 56 accepted paper proposals remain protected.

The four preserved student acceptance rounds ended with previous-school students assigned to Princeton on mixed historical pages and undated former members of older labs. No new acceptance round has been consumed. The recorded limit is four; existing owner decisions must be reconciled before another round. Source-family diagnosis and an exact repair proposal can proceed without changing that limit.

A further build prerequisite was found before rebuilding: the exact legacy collection referenced by the prior native build was removed locally during archive cleanup. Its saved deletion receipt identifies private Hugging Face archive `site-history/data/00007.tar`, member `princeton-live-20261015/atlas/data/collection-princeton.json.gz`, SHA-256 `675b63b8b8ab5c256e1f612b26c760102358f63f819dcfe8f6a636511a5ec33b`, 15,130,814 bytes. A different local collection is not a substitute. The ordinary preflight missed this fallback; the CMU branch now includes a tested guard for legacy collection inputs.

The unauthenticated archive request returned HTTP 401. Automatic approval review rejected probing alternate credential files. Explicit approval has been requested for the exact restore; no credentials have been read through that rejected action, and no workaround is attempted.

A separate worktree and private candidate exist. No Princeton scientific decisions, native products, acceptance rounds or final audit verdicts have changed. `initial-gates.json` and `initial-proposal-inventory.json` bind the diagnosis; the revised build-preflight receipt remains in `scratch/princeton-stage06-20261220/revised-build-preflight.json`.

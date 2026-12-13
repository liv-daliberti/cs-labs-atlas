# Storage cleanup — 2026-12-13

Removed all 35 identified historical atlas compatibility links from `/n/fs/resemble`. Target inode and size checks confirmed the underlying data was retained. The reversible link map is retained with the migration receipts; no replacement compatibility links were created.

Moved the two remaining school bundles into `schools/michigan/work/` and `schools/northeastern/work/`, the latest school-table report into `reports/schools/`, and the remaining Northeastern parent scratch into its school work folder. These were same-filesystem renames with matching inodes. Updated `DATA-INDEX.txt` and `reports/INDEX.txt` to canonical paths.

Retired **97 completed-job code copies**, reclaiming an estimated **228,312,176,640 allocated bytes (212.63 GiB)**. Every file was read and compared with its pinned Git commit. Unique changed and untracked files were archived, with archive hashes verified before retirement. All 97 retired directories are absent; all retained delta archive hashes were rechecked at closeout. **74 restoration commits** are protected by local `refs/archive/storage-organize-20261213/` references.

Filesystem free space at the final check was **375 GiB, 97% used**, compared with the user's initial 187 GiB / 99% observation. This shared-filesystem reading also reflects concurrent work; the verified retirement byte total above is the cleanup-specific estimate.

Original captures, PDFs, reviewed observations, releases, failed source trials and audit receipts were retained. Functional reviewed/store/runtime links remain. Unrelated projects and the functional legacy environment were left in place.

## Evidence and restoration

Durable migration folder: `/n/fs/resemble/homogenizing-science/archive/migrations/storage-organize-20261213/`.

- `parent-alias-removal-receipt.json`: all 35 removed links and original target metadata.
- `bundle-relocation-receipt.json`, `parent-scratch-relocation.json`: original/new locations and rename checks.
- `retirement-closeout.json`: all six batch receipts, byte total, and protected Git references.
- Per-copy `*-retirement-proof.json`: file-level original comparisons and any originally missing Git paths.
- Per-copy `*-unique-delta.tar.gz`: retained files that differ from the pinned Git tree.

To restore a retired code copy, extract its pinned commit with `git archive` into an empty directory, remove the paths recorded as `missing_git_files` (they were absent in the original copy), then overlay the retained unique-delta archive. Verify against the per-file proof. Content was preserved; older receipts do not promise every filesystem mode or timestamp.

The timeout of the second cleanup job and all producer logs remain recorded. The final six-copy job completed successfully; the closeout verifier checked all 97 copies together.

Two additional clean, merged worktrees (`table-finish-1212` and `gate2-to3-tools-1213`) were removed through Git after confirming that their ignored files contained only disposable bytecode/test caches and that no active producer referenced them. Their commits have protected restoration references and exact restore commands in `finished-worktrees-retirement.json`. This reclaimed an additional estimated **5,169,597,440 allocated bytes (4.81 GiB)**, bringing the cleanup total to **233,481,774,080 bytes (217.45 GiB)**.

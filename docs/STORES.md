# Full-text stores: layout, writers, retention and backup (2026-10-31; ROADMAP item 11)

One store per school, `stores/<school>/` (paths from `paths.sh` / `tools/atlas_paths.py`, `$CS_ATLAS_STORES`).

## What a store holds

| path | what | kept |
|---|---|---|
| `catalog.sqlite` | works, candidates, attempts, assets, access_review: the record of every copy and every try | the one authoritative record |
| `objects/<sha256>.pdf` / `.xml` | the files, content-addressed: one file per distinct content, shared by every work that has it (dedup by sha256) | while a work references it |
| `by_lab/<lab>/<year>--<work>.pdf` | symlinks into `objects/` | rebuilt by the collector |
| `quarantine/robots-ai/` | copies taken from paths robots.txt disallows for an Anthropic crawler, moved out of `objects/` (`fulltext-push/quarantine_robots_ai.py`), with `manifest.jsonl` (work, both paths, sha256, URLs, rule) | kept; `restore` reverses a move |
| `quarantine/identity-rejected/` | files the download-time identity rule rejected (`collector_wrapper.py`), with `manifest.jsonl` | the newest 500 files; older files are deleted (they are not papers), their manifest lines stay |
| `staged/requeued-attempts.jsonl`, `staged/reverted-downloads.jsonl`, `staged/restored-downloads.jsonl` | every attempt row a tool deleted, every download a tool reverted or restored | kept (append-only logs; they make each step reversible) |
| `backups/catalog.<reason>-<date>.sqlite` | catalog snapshots taken before a bulk change | the newest 3 per store |
| `loop-state.json`, `loop.log` | the download loop's state and log | `loop.log` may be rotated by size |

## Required layout

`fulltext-push/store_layout.py` creates `objects/`, `sources/`, `staged/`, `by_lab/`, `discovery/`, `quarantine/` and `summary.json`
when they are missing, and refuses to start when there is no `catalog.sqlite`. The download loop and the collector wrapper
run it before anything else (2026-10-31: a store created without `sources/` failed every attempt as `worker_error`).

## One writer per catalog

- **The loop lock.** One download loop per store holds `<store>/.loop.lock` for its whole life (`fulltext-push/lab_first_loop.py`);
  a second loop exits at once.
- **The catalog write lock.** Every write transaction holds `<store>/.catalog-write.lock` from its first write to its commit
  (`fulltext-push/catalog_lock.py`). The holders:
  - the collector, through `collector_wrapper.py`: each saved result, the start-of-pass reclassification and requeue;
  - the channels' candidate writes (`ftp_common.write_batches`, which `write_candidates` and `add_works` use);
  - the recovery and review tools: `requeue_causes`, `revert_downloads` (revert and restore), `review_access apply`,
    `quarantine_robots_ai apply`, `identity_review apply`.

  Each hold is one short transaction (a batch of at most 200 rows, or one work). A writer that cannot get the lock within
  30 minutes refuses with `CatalogBusy` instead of writing beside another.
- **Vendored writers take it too** (ROADMAP #20, 2026-11-02): the Princeton package importers (`import_all_when_free.py` runs each
  package import in a child under `catalog_lock`; `import_when_free.py` the same) and the Infoscience and DSpace resolvers
  (`epfl_infoscience_rest.py`, `mit_dspace_rest.py`: the candidate insert holds the lock). The importers take
  `backup_catalog(store, 'before-import')` once before their first package; the resolvers back up first when they add more than
  1,000 candidates. An import holds the lock for its whole package, so the collector's writers wait (up to 30 minutes) while it
  runs; the importers already wait for a non-collecting phase. Tests: `tests/test_vendored_writers_take_the_lock.py`.

## Backup and retention policy

- **The catalogs are the record.** Any bulk catalog write (more than 1,000 rows, or any `apply` step) takes a locked
  snapshot first: `catalog_lock.backup_catalog(store, '<reason>')` (also `ftp_common.backup_catalog`), sqlite's online
  backup taken while holding the catalog write lock, into `backups/catalog.<reason>-<date>.sqlite`. It keeps the newest 3
  `catalog.*.sqlite` per store. The apply paths of `identity_review`, `quarantine_robots_ai`, `review_access`,
  `requeue_causes`, `revert_downloads` and `repath_evidence` call it before their first write; a new bulk writer must too.
  A log of every changed row in `staged/*.jsonl` does not replace it (2026-10-31: a 600k-row repath ran without one). Each is a few hundred MB to
  2 GB, so no more copies than that on shared storage.
- **Files are not duplicated.** `objects/` is content-addressed; nothing copies it. A file leaves `objects/` only by an
  `os.rename` into a quarantine directory, with a manifest line, never by deletion. The one exception is a rejected file
  in `quarantine/identity-rejected/` beyond the newest 500: it is not a paper, so it is deleted.
- **Releases** (`releases/<id>/`) copy the derived packages, never the stores.
- **No store data enters git.** The repository holds code, docs and reviewed inputs only.
- **Quotas.** Read `df` on the share (`df -h /n/fs/resemble`), never `du` over the stores. Scope any listing to one store
  directory with a bounded depth.

## Explicit external object storage

When the project filesystem is below its 250 GiB download floor, new retrievals may use a separate filesystem with sufficient headroom. Existing objects stay in place. `recover_missing.py` uses the unchanged guarded collector, saves new bytes on the named staging volume, takes consistent pre-registration catalog backups there, and registers verified copies through canonical `objects/<sha256>.pdf|xml` references.

An external reference counts only when the store's `.external-object-paths.json` explicitly binds that exact relative object name to its resolved physical path, SHA-256 and byte count (`version: 1`, `objects: {relative_path: {real_path, sha256, bytes}}`). It authorizes no directory or other object. Ordinary identity, full-article content and actual checksum/byte-count checks still apply. Unregistered references outside the store remain ineligible; unavailable staging files stop counting. Registration records the external storage path, source URL and original catalog backup in the catalog receipt. Scratch-backed files must be migrated to durable storage before scratch retention expires; preserving the canonical object names keeps consumers stable.

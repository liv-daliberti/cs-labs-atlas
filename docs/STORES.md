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
| `backups/catalog.<reason>-<date>.sqlite` | catalog snapshots taken before a bulk change | the newest 2 per store, plus any under six hours old (owner 2026-12-11) |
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
  backup taken while holding the catalog write lock, into `backups/catalog.<reason>-<date>.sqlite`. It keeps the newest 2 (plus any under six hours old)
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

## Recovery uses the original school stores

All recovered paper bytes stay in the original school's store. The guarded recovery collector uses `store/staged/<run-name>/<school>/` while validating a candidate; accepted files are registered as regular `objects/<sha256>.pdf|xml` files. Catalog backups stay in the school's existing `backups/` directory. No alternate object storage or external object references are used.

Recovery control metadata lives in the project, and a run outside the project is rejected. The owner approved a 100 GiB minimum free-space threshold for this recovery campaign (D-0110, 2026-12-04); new downloads wait below that level. Migration of already recovered files preserves their checksums and original catalog associations. Files outside a store remain ineligible regardless of an old external-registration file.

The 10,000-paper campaign (`recover_campaign.py`, `recover-campaign.slurm`) freezes the initial missing-paper inventory across all 40 schools and the prior usable-text input. Exact identifiers, DOI and accepted edition links define papers; availability in any school excludes a paper from the new-paper count. Recovered copies also collapse by identical SHA-256. Each counted copy must be registered in its original catalog, pass native copy quality and match the actual regular object's checksum. `PROGRESS.json` and `new-papers.csv` record progress. Completed batches lead to fresh batches of up to 1,000 candidates per school, carrying every earlier URL outcome forward, including refusals. Exhausted sources produce an attention report rather than retrying denied URLs or claiming the target was reached.

A later campaign (second one: 2026-12-06) starts from its own inventory: a `recover-missing.slurm dispatch` run with `RECOVERY_LIMIT=0`, whose `PRIOR-RUNS.json` lists the earlier campaigns' runs so their URL outcomes are never repeated. `RECOVERY_CAMPAIGN_LEASE` and `RECOVERY_CAMPAIGN_TASKS` name its lease and queue tasks and are required. `ATLAS_ROBOTS_PAPERS=1` (owner 2026-12-06, off by default, set only on that campaign's monitor) lets robots.txt Disallow rules through for paper URLs, including groups naming AI crawlers (D-0111 and its follow-up); `fulltext-push/robots_papers.py` lists what stays refused (subscription publishers, login hosts, a few hosts with their own routes). `ADDED-SCHOOLS.json` in the campaign run lists schools outside the frozen baseline whose own store's copies also count (owner 2026-12-06: `northwestern`), with the same storage, quality and duplicate checks. The third campaign (owner 2026-12-07) freezes 44 schools: the 40 plus Northwestern, Tel Aviv, Edinburgh and MPG, whose own loops do the downloading. `PRIOR-PAPERS.json` lists the earlier campaigns' `new-papers.csv` files; a file they counted is never counted again.

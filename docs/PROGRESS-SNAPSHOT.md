# One progress dataset for the table and website

`tools/progress_snapshot.py` prepares a local reconciliation candidate. It does
not publish, change the existing report, run collectors, admit discovery papers,
complete gates, or replace evidence-backed measurements with newer-looking dates.

## Freeze once

From a research-code worktree, using paths from `paths.sh`:

```sh
. ./paths.sh
"$CS_ATLAS_PY" tools/progress_snapshot.py freeze \
  --report "$CS_ATLAS_CODE/reports/schools/easy-wins-20261126" \
  --site "$CS_ATLAS_ROOT/site-release-closeout-20261220/.sites-checkout" \
  --receipt "$CS_ATLAS_ROOT/site-release-closeout-20261220/release-completion.json" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --snapshot-id release-table-gap-20261220.1
```

The supplied Site checkout must be clean and match the publication receipt's
commit. Capture retains the exact working Markdown and CSV, ranked and onboarding
snapshots, copy inventories, linked notes, published progress views, hierarchy
counts, code/copy projections, original release observations, renderer/exporter,
and publication receipts. The manifest records original paths, bytes, hashes,
capture time, and the research working-copy state. Double reads reject concurrent
source changes. Existing freezes cannot be overwritten.

This is a bounded progress baseline, not a duplicate of the entire website or
research corpus. The publication receipt and existing release manifest identify
the retained packages and code. Full paper bytes and discovery record archives
are not copied into it. Linked notes are retained with original link-to-frozen-file
mapping; inventory/archive packaging and admission remain later work.

```sh
"$CS_ATLAS_PY" tools/progress_snapshot.py verify --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline"
```

## Build and inspect

```sh
"$CS_ATLAS_PY" tools/progress_snapshot.py build \
  --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/candidate"
```

`progress-snapshot.json` is the shared structured dataset, defined by
`schemas/progress/school-progress-snapshot.schema.json`. This preparation schema
is separate from the native-package schema registry; it does not change native
gate validation or the generated native data dictionary. It contains stable school keys,
field display values, selection policy, every source observation, measurement
dates, numerators, denominators and cohort definitions. A capture/projection time
does not refresh scientific observations. Unavailable dates or counts remain null.

The field's selected display value is **not a correctness decision**. Existing
release values are retained by default while disagreements remain unresolved.
Tracking-only discoveries are local candidates, not promised public downloads.
Their original Markdown links remain in field evidence; all rendered views show
the same plain-text label without creating broken hosted links. `agreed` means
the supplied display strings agree; it does not certify freshness or scientific
acceptance. Denominator disagreements receive separate ledger items even when
rounded display strings agree.

`reconciliation-ledger.json` and `.csv` record each school/field gap, observed
values and dates, open status and required resolution. Kinds distinguish value
and denominator mismatches, missing release metadata, unavailable copy inventories,
fields hidden only in the website UI, incomplete independent reviews, and missing
summary/AI-coverage views. These counts overlap; they are actions, not unique
schools or lost-paper counts. This first capture deliberately resolves no research
disagreement. Later fixes must update the shared dataset with explicit evidence,
not hand-edit generated files or silently prefer a larger/newer value.

## Render from that dataset only

```sh
"$CS_ATLAS_PY" tools/progress_snapshot.py render \
  --dataset "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/candidate/progress-snapshot.json" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/rerender"
```

The same dataset generates `school-progress.json` (a local website-data candidate),
`school-progress.csv`, `school-progress.md`, the ledger, and the comparison summary.
`outputs.json` binds every generated file to the baseline and dataset hashes.
Rendering never reads live research files or the old CSV/Markdown. These outputs
must agree cell-for-cell and can be reproduced without the original sources.

The website candidate retains schema-1 `rows` compatibility while adding field
evidence references, the complete column list and an explicit local-candidate
marker. It is not copied into the existing website. The legacy website renderer
and mutable research-report generator remain unchanged until the later UI and
release-integration steps. This avoids publishing unreconciled measurements or
overwriting another session's table edits. Deploy only through `docs/PUBLISHING.md`
in the Site checkout after the remaining release-gap steps are complete.

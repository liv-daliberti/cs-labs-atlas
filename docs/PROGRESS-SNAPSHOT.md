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

## Steps 4–6: reconcile against the frozen publication cohort

`tools/progress_reconcile.py capture` adds a separately versioned input manifest
without changing the baseline. The capture reads published school shards bound by
their asset hashes and the publication receipt's original input manifest. For the
43 discovery exports named by the frozen table, it checks lab counts, nonempty lab
counts and record totals against the original per-lab indexes and citation lists.
It streams citation metadata into per-school gzip downloads and retains an index
of every lab, including empty ones. Candidate status is explicit. Local paths,
reviewer names, raw listing quotations and full-paper bytes are excluded from
these downloads. Source files are checked for changes during capture. Completed
batch checkpoints permit resuming after a mechanical interruption.

For code-count differences, the capture reads the native per-paper review reports,
recomputes identity fingerprints from the immutable publication paper packages,
and retains only outcomes passing the existing publisher's identity, date,
repository-relationship and quoted-source proof checks. Summary counts alone do
not promote code links. Held outcomes remain in the reconciliation evidence.

Run capture as a pinned, restartable Slurm job with explicit CPU, memory and time
limits, using `paths.sh` and `tools/job_code_snapshot.sh`. Run `sbatch --test-only`
before submission. The input/output arguments are:

```sh
"$CS_ATLAS_PY" tools/progress_reconcile.py capture \
  --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --dataset "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/candidate/progress-snapshot.json" \
  --site "$CS_ATLAS_ROOT/site-release-closeout-20261220/.sites-checkout" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciliation-inputs"
```

Once capture completes, derive the new candidate using only frozen inputs:

```sh
"$CS_ATLAS_PY" tools/progress_reconcile.py reconcile \
  --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --dataset "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/candidate/progress-snapshot.json" \
  --inputs "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciliation-inputs" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciled"
```

The copy projection matches every current eligible paper to the frozen inventory
by exact work key, or an explicit unique OpenAlex identifier when an inventory
uses a different key. DOI-only, title and fuzzy joins do not qualify. Bibliographic
conflicts, ambiguous identifiers and unobserved papers stay held/unknown. Negative
or unconfirmed outcomes are never interpreted as proof that no copy exists.
Per-school percentages describe that school's inventory at its recorded date;
the shared positive-copy index is a union of compatible observations and grants
no additional reader access. All 105 source inventories can be supplied without
claiming that their paper cohorts are complete.

PI/student/paper counts describe the published package rather than mixing in a
different research cohort. Code counts are recomputed from the exact per-paper
review index used for links. Scores use the established 30/20/20/20/10 weights
only when PI, student and paper package hashes agree and required components are
available. Unresolved copy cases define lower and upper score bounds. A numeric
score is shown only when both bounds round to the same one-decimal value; these
bounded scores carry an asterisk and retain every held case. Inconsistent cohorts,
missing components or bounds spanning different displayed values retain withheld
scores, with reasons. Ranking uses displayed scores and alphabetical ties rather
than claiming a precise ordering inside unresolved intervals. Gate/home review dates and provisional-score qualifications
remain explicit. Recomputing a score does not complete an independent review.

Resolved ledger rows retain their original conflicting observations and add the
selection rationale. Unresolved scores, held reviews and incomplete inventories
remain open alongside the UI and audit work reserved for steps 7–10. The new
download metadata and local copy/code projections are covered by `outputs.json`.
This command never publishes or changes canonical native data or the shared table.

Verify the actual candidate, including every discovery download, without network
access or a deployment:

```sh
"$CS_ATLAS_PY" tools/progress_reconcile.py verify \
  --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --inputs "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciliation-inputs" \
  --candidate "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciled" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/verification-456.json"
```

This checks the frozen input and output hashes, schema, JSON/CSV/Markdown agreement,
exact per-paper code counts, copy denominators, score rounding bounds, all-lab and
per-school bibliography counts, public download fields and preserved independent
review state. It does not replace the later browser and release-pipeline checks.

## Repair withheld cohorts without mixing package versions

`tools/progress_cohorts.py` captures the current native packages for the twelve
schools whose v87 package hashes differ from the measured research table. It uses
the existing read-only `stage_gate` evaluations and native progress measurement,
then the existing Site hierarchy builder, scope builder and asset packer. The
other 93 rendered school shards must remain byte-identical. Discovery exports,
reader admission and the earlier verified snapshot remain separate and intact.

The capture is a restartable pinned Slurm job. Completed measurements can be reused
with the same source commit and unchanged source hashes. A completed, checksummed
native input manifest resumes the projection directly without remeasuring or
rereading mutable science inputs. Retained public assets are restored by their
original asset hashes before scope generation; this includes small university
shards that are absent from the source archive's large-object chunks.

```sh
"$CS_ATLAS_PY" tools/progress_cohorts.py \
  --baseline "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/baseline" \
  --prior "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/reconciliation-inputs" \
  --original-site "$CS_ATLAS_ROOT/site-release-closeout-20261220/.sites-checkout" \
  --site "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/cohort-site" \
  --output "$CS_ATLAS_ROOT/reports/schools/release-table-gap-20261220/cohort-inputs"
```

Run `progress_reconcile.py reconcile` and `verify` against `cohort-inputs` into a
new `cohort-repaired` directory. Its native metrics and source hashes replace only
the named cohorts. Original observations stay available for comparison; fresh gate
evaluations can still fail and never constitute new independent audit decisions.

Two scoring/identity distinctions matter:

- A known empty eligible-paper set is not a missing observation. Following the
  native report's scoring policy, it earns zero copy completion credit and a
  provisional score. This makes no claim that a university produced no papers.
- A quality-confirmed copy matched by exact work/OpenAlex key and the same
  nonempty normalized DOI may have a different version year. Keep the accepted
  paper date and copy-version date separately. A shared copy index retains the
  observed version years instead of arbitrarily selecting one publication year.
  Conflicting DOIs and unanchored year differences remain held. This copy-only
  rule does not alter paper attribution, appointment dates or code fingerprints.

The manifest identifies the projection as provisional and incomplete. A numerical
score is not a completed school, a new research release, or authorization to host
additional full papers. Deployment remains a later workflow step.

# Stage 11: code associated with each paper

Requested by the owner on 2026-12-04. Every university and PI lab tracks the
search for code associated with each paper in its current admitted package.
Keep stages 0–10 and their existing release rules; Stage 11 is a parallel
collection track that starts when papers enter the catalogue. It also applies
to already released schools. It does not change the existing progress score.

The unit is the unique paper (`work`, falling back to `oa`), using the same
identity as the copy counter. All labs containing that paper share its search
result. Student-paper links point into this lab-paper inventory. Do not add
unadmitted papers, deduplicate by title, or equate a GitHub search hit with
confirmed code. The inventory is recomputed from the current native package;
new papers start pending and removed papers stop contributing to coverage.
Changes to the paper's identity metadata reopen its review. Historical review
records remain in the store.

## Run the track

```sh
bin/atlas paper-code status ucsd --write
bin/atlas paper-code status all --write
bin/atlas paper-code queue ucsd --limit 50
bin/atlas paper-code queue ucsd --pi 'PI Name' --limit 10
bin/atlas paper-code record ucsd /path/to/review.json
bin/atlas stage-gate ucsd 11 --record
bin/atlas closeout stages ucsd
```

`status --write` inventories papers, discovers candidate code links already in
their metadata, and writes `paper-code.json` (every paper),
`paper-code-summary.json` and `STAGE-11.md` (every PI lab) in the school's routed
reports directory. `queue` supplies exact keys, identity fingerprints, candidate
links and search URLs. The queue is bounded and can be resumed by lab. These
commands make no network calls. The gate passes when a nonempty current paper
inventory has a completed, evidenced outcome for every paper. An empty or
missing package never passes by default.

For each queued paper:

1. Inspect stored paper text, first/last pages, code-availability statements,
   supplementary files, existing source captures and the paper landing page.
2. Follow its project page and author/lab publication entry to code. Search
   GitHub using the exact title, DOI/arXiv ID, method name and author names.
3. Search the wider web for code on GitLab, Bitbucket, institutional hosts,
   Zenodo, Software Heritage, Hugging Face or other archives. A project or model
   page alone does not establish available source code. Inspect the destination
   and verify its exact paper association.
4. Record an outcome with captured source bytes and literal quotes. Record
   multiple repositories when appropriate and label official/author code
   separately from a third-party implementation. Record a commit, release or
   archive version and license in the repository entry when visible; do not
   infer permission to redistribute code from the existence of a link.

Use local sources first, then the existing `school_web.py`/research fetchers
under the access policy in SCHOOL-PROCESS.md. Respect robots and host holds;
never bypass access controls. A denied or unfinished search is `blocked`, not
`not_found`. A completed negative search means no code was located as of the
review date; it does not prove that no code exists. Recheck negative results
when new evidence appears. This stage collects links and association evidence;
it does not clone or execute repositories.

## Review record

Copy `paper` and `fingerprint` from the current queue. A positive example:

```json
{
  "paper": "https://openalex.org/W123",
  "fingerprint": "COPY_FROM_QUEUE",
  "status": "found",
  "reviewed_by": "YOUR_SESSION",
  "note": "Project page links this repository; README names the exact paper and DOI.",
  "searches": [
    {"route": "paper", "url": "https://example.edu/paper", "query": "exact paper title", "outcome": "Followed project code link"}
  ],
  "evidence": [
    {"url": "https://example.edu/project", "file": "/path/to/captured-source.html", "sha256": "SHA256_OF_FILE", "quote": "Code for Exact Paper Title: https://github.com/author/project"}
  ],
  "repositories": [
    {"url": "https://github.com/author/project", "relationship": "official", "evidence_sha256": "SHA256_OF_FILE", "match_basis": "Project names the exact title and links its implementation", "commit": "optional inspected commit", "license": "optional observed license"}
  ]
}
```

`record` checks source hashes and literal quotes against local UTF-8 files,
stores their bytes, and appends the review to `store(school)/paper-code.sqlite`.
An updated decision is a new review; old decisions and evidence are retained.
Only records for the current exact identity are counted. Preserve this SQLite
file alongside the other collection stores; derived reports can be regenerated
from it.

Outcomes:

| Status | Meaning | Search complete? | Code found? |
| --- | --- | --- | --- |
| pending | No current review or candidate | No | No |
| candidate | Possible link in metadata, association not reviewed | No | No |
| found | Confirmed repository or code archive with association evidence | Yes | Yes |
| not_found | Paper inspected, GitHub and wider web searched; no code located | Yes | No |
| not_applicable | Source-backed explanation that this paper has no code artifact to collect | Yes | No |
| blocked | Access refusal or unresolved association prevents completion | No | No |

Every recorded outcome needs `reviewed_by`, `note` and `evidence`.
`not_found` additionally requires `searches` with the routes `paper`, `github`
and `web`, each with `url`, `query` and `outcome`; use those entries to record
the actual inspection and search findings. Other outcomes may include the same
search history. Never mark theoretical papers not applicable solely by genre.
Only `found` may have confirmed `repositories`. Each repository needs a URL,
relationship (`official`, `author`, `third_party`), evidence hash and match basis;
its URL must occur in the cited source quote.

## Monitor collection

The all-school `table.md`, CSV and text renderers show **Code searched (papers)**
and **Code found (papers)** as separate counts over the current unique-paper
denominator. Each school report also exposes pending, candidate, blocked,
not-found and not-applicable totals by lab. A paper is counted once per school
and once in each lab containing it; lab totals need not sum to school totals.

The dashboard reads the small summary report and checks its native-inventory
and review-store signatures. Missing or changed inputs show unmeasured/stale
until `status SCHOOL --write` runs again. Code observations have their own
timestamps in `snapshot-ranked.json`; they never replace older student, copy
or gate measurement times. Refresh the code reports after a native rebuild or
review batch, then run the existing `render.py` with `PYTHONPATH="$PWD/tools"`.


## Full-catalogue first pass

`tools/paper_code_collect.py inventory` freezes the campaign school list and
counts every current unique paper and PI lab. Schools without a usable native
package remain explicitly awaiting an inventory. No school or lab is selected
by its likelihood of publishing code.

The restartable `scan` workers create a queue entry for every admitted paper,
resolve stored copies by accepted work/OpenAlex/DOI identities, check asset
quality, and extract repository leads from local PDF/XML text. Bibliography
links and framework dependencies are candidates only. A completed local scan
is not a completed Stage 11 search and never produces `not_found` or
`not_applicable`. Papers without usable local text stay in the web-research
queue.

`verify` workers inspect repository destinations with the existing school host
holds, robots rules, captured HTTP responses and shared-origin pacing. An
automatic positive needs a code statement in the identified paper, its exact
title or DOI in the repository README introduction, and actual source entries
in the repository navigation. Otherwise the candidate remains unresolved or
blocked. Evidence is written to the canonical store before the queue item is
completed, so interrupted workers can be restarted safely. Changed paper
fingerprints reopen their scan. Confirmed outcomes resolve every lab that
contains the paper.

```sh
PYTHONPATH=tools "$CS_ATLAS_PY" tools/paper_code_collect.py inventory
PYTHONPATH=tools "$CS_ATLAS_PY" tools/paper_code_collect.py scan --school epfl --limit 50
PYTHONPATH=tools "$CS_ATLAS_PY" tools/paper_code_collect.py verify --school epfl --limit 25
PYTHONPATH=tools "$CS_ATLAS_PY" tools/paper_code_collect.py status --school epfl
PYTHONPATH=tools "$CS_ATLAS_PY" tools/paper_code_collect.py queue --school epfl --limit 50
```

The inventory is `scratch/paper-code-all-20261210/inventory.json`; each school's
routed work directory contains `paper-code-collection/queue.sqlite`, retained
source bytes, and `progress.json`. Canonical code-found counts remain in the
school reports and existing all-school table. The queue exposes paper, GitHub
and wider-web research URLs for every unresolved paper; the automated first
pass does not substitute for those remaining research routes.

Submit `tools/paper-code-collect.slurm` from a committed worktree using
`atlas submit --from-worktree`. Set `ATLAS_CODE_ACTION=inventory` first. Use the
inventory's school count for the scan array bound, with at most four concurrent
scans. Submit the same array with `ATLAS_CODE_ACTION=verify`, at most two
concurrent workers, and `--dependency=aftercorr:SCAN_JOB_ID`. The array includes
all configured universities, including explicit waits for missing inventories.
Jobs use pinned code snapshots, explicit CPU/memory/time limits, and durable
per-school queues. Re-running the same action resumes remaining work.

A final non-array `ATLAS_CODE_ACTION=report` job, dependent on completion of the
verification array, refreshes the canonical school code reports and table.
It acquires the integration lock and renders into scratch first. It updates
only code observations after checking that all other measurements are identical
and the current progress inputs have not changed. A busy integration lock
leaves an explicit deferred table refresh; collection results remain saved.

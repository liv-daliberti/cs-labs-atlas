#!/bin/bash
# Read-only catalog review: source matching and physical copy checks, no import.
#SBATCH --job-name=purdue-vt-reuse-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:59:00
#SBATCH --signal=B:USR1@900
#SBATCH --output=fulltext-push/logs/purdue-vt-reuse-review-%j.out
set -u
. "${CS_ATLAS_CODE:-$SLURM_SUBMIT_DIR}/paths.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/loop_job.sh" || exit 1
export LR_SCHOOLS="purdue vt" LR_SOURCE_SCHOOLS=all LR_SOURCES_MATCH_ONLY=1
export CS_ATLAS_FT_LOCAL_REUSE="${LR_DATA:?set private LR_DATA directory}"
export COPY_QUALITY_CACHE_DIR="$CS_ATLAS_FT_LOCAL_REUSE/quality-cache"
mkdir -p "$COPY_QUALITY_CACHE_DIR" || exit 1
cd "$CS_ATLAS_FULLTEXT_PUSH/local-reuse" || exit 1
RESTART_LOG="$CS_ATLAS_FT_LOCAL_REUSE/restarts.jsonl"
export REUSE_REVIEW_SCRIPT="${REUSE_REVIEW_SCRIPT:-$SLURM_SUBMIT_DIR/reports/schools/purdue-vt-stage3-20261129/copy-review/review-reuse.slurm}"
review_pass() {
    trap 'kill -TERM "$child" 2>/dev/null; wait "$child"; exit 143' TERM INT
    exec 7>"$CS_ATLAS_FT_LOCAL_REUSE/.run.lock"
    flock -n 7 || exit 0
    "$CS_ATLAS_COLLECTOR_PY" -I -u lr_common.py snapshot &
    child=$!
    wait "$child" || exit $?
    "$CS_ATLAS_COLLECTOR_PY" -I -u reuse_import.py plan &
    child=$!
    wait "$child" || exit $?
    "$CS_ATLAS_COLLECTOR_PY" -I -u - <<'PY' &
import datetime
import json
import os
import runpy
from pathlib import Path

module = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse' / 'reuse_import.py'))
out = Path(os.environ['CS_ATLAS_FT_LOCAL_REUSE'])

def save_review(school, accepted, stamp, dry):
    assert dry is True
    doc = dict(school=school, reviewed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               dry=True, imports_performed=0, accepted=accepted)
    (out / f'accepted-{school}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    return len(accepted)

# The existing importer performs its unchanged physical PDF, SHA, title/DOI and
# quality checks. Its catalog-writing callback is replaced by a report writer;
# dry=True independently prevents object placement or proposal status changes.
module['do_import'].__globals__['write_school'] = save_review
module['do_import'](dry=True)
PY
    child=$!
    wait "$child"
}
export -f review_pass
run_restartable "$REUSE_REVIEW_SCRIPT" -- bash -c review_pass

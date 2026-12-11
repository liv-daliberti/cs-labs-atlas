#!/bin/bash
#SBATCH --job-name=paper-code-all
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=12:00:00
#SBATCH --exclude=node014,node302,node805,node808
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_SNAPSHOT"
# Each task owns a school queue. Submission sets the action and the array bound
# from inventory.json; concurrency is capped at four scans or two verifiers.
action=${ATLAS_CODE_ACTION:-scan}
heartbeat_pid=""
cleanup() {
    if [ -n "$heartbeat_pid" ]; then
        pkill -P "$heartbeat_pid" 2>/dev/null || true
        kill "$heartbeat_pid" 2>/dev/null || true
        wait "$heartbeat_pid" 2>/dev/null || true
    fi
    snapshot_remove
}
trap cleanup EXIT
if [ "$action" = inventory ] || [ "$action" = report ]; then
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/paper_code_collect.py" "$action"
else
    # The review claim stays live while collection jobs are active.
    (while sleep 600; do
        "$CS_ATLAS_SNAPSHOT/bin/atlas" task heartbeat PAPER-CODE-ALL-RUN-1210 \
            --job "${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}" --running >/dev/null 2>&1 || true
    done) &
    heartbeat_pid=$!
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/paper_code_collect.py" "$action" --school-index "$SLURM_ARRAY_TASK_ID"
fi

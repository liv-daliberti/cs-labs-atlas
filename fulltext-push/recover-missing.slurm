#!/bin/bash
#SBATCH --job-name=known-fulltext-recovery
#SBATCH --partition=all
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS:$CS_ATLAS_FULLTEXT_PUSH${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1 WAYBACK_HOLD=1 COLLECTOR_DEFER_COOLDOWN=1 OPENBLAS_NUM_THREADS=1
recovery_shard=${RECOVERY_SHARD:-${SLURM_ARRAY_TASK_ID:-0}}
set +e
"$CS_ATLAS_PY" -u "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" "${1:?stage}" --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT" --shard "$recovery_shard" --workers 4 --limit "${RECOVERY_LIMIT:-250}"
rc=$?
set -e
if [ "$1" = fetch ]; then
    "$CS_ATLAS_PY" "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" publish --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT" --shard "$recovery_shard"
fi
# The dispatcher resumes incomplete schools from committed per-URL attempts.
if [ "$rc" = 75 ]; then exit 0; fi
exit "$rc"

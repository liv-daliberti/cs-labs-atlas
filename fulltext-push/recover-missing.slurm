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
export PYTHONDONTWRITEBYTECODE=1 WAYBACK_HOLD=1 COLLECTOR_DEFER_COOLDOWN=1 OPENBLAS_NUM_THREADS=1
recovery_shard=${RECOVERY_SHARD:-${SLURM_ARRAY_TASK_ID:-0}}
set +e
"$CS_ATLAS_PY" -u "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" "${1:?stage}" --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT" --shard "$recovery_shard" --workers 4
rc=$?
set -e
if [ "$1" = fetch ]; then
    "$CS_ATLAS_PY" "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" export --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT"
fi
if [ "$rc" = 75 ]; then
    sbatch --test-only --chdir="$CS_ATLAS_CODE" --partition=all --cpus-per-task=4 --mem=16G --time=00:59:00 --exclude=node302,node014,node805,node808 "$CS_ATLAS_FULLTEXT_PUSH/recover-missing.slurm" fetch
    sbatch --parsable --job-name=known-fulltext-recovery --chdir="$CS_ATLAS_CODE" --partition=all --cpus-per-task=4 --mem=16G --time=00:59:00 --exclude=node302,node014,node805,node808 --dependency=afterany:"$SLURM_JOB_ID" --export=ALL,RECOVERY_SHARD="$recovery_shard" --output="$RECOVERY_RUN/logs/fetch-%j.out" "$CS_ATLAS_FULLTEXT_PUSH/recover-missing.slurm" fetch
    exit 0
fi
exit "$rc"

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
# RECOVERY_EXCLUDE: schools prepare must not select (space-separated; default the two schools with their own live loops).
# 2026-12-04: the goal-10k campaign adds ntu, whose round-1 batch verified 1 of 800 attempts (needs_access_review).
set +e
# shellcheck disable=SC2086  # word splitting of RECOVERY_EXCLUDE is intended
"$CS_ATLAS_PY" -u "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" "${1:?stage}" --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT" --shard "$recovery_shard" --workers 4 --limit "${RECOVERY_LIMIT:-250}" --exclude ${RECOVERY_EXCLUDE:-purdue uiuc}
rc=$?
set -e
if [ "$1" = fetch ]; then
    "$CS_ATLAS_PY" "$CS_ATLAS_FULLTEXT_PUSH/recover_missing.py" publish --run "$RECOVERY_RUN" --report "$RECOVERY_REPORT" --shard "$recovery_shard"
fi
# The dispatcher resumes incomplete schools from committed per-URL attempts.
if [ "$rc" = 75 ]; then exit 0; fi
exit "$rc"

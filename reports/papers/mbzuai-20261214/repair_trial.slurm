#!/bin/bash
#SBATCH --job-name=mbzuai-source-repair-trial
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node016
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mbzuai-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
export SQLITE_TMPDIR="$CS_ATLAS_SCRATCH/mbzuai-papers-20261214/sqlite-temp-${SLURM_JOB_ID:?}"
mkdir -p "$SQLITE_TMPDIR"
export CS_ATLAS_CODE="${MBZUAI_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$MBZUAI_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$MBZUAI_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$MBZUAI_PRIVATE_ROOT/listings"
args=(--write)
if [[ "${MBZUAI_REPAIR_PILOT:-0}" == 1 ]]; then args+=(--pilot); fi
if [[ "${MBZUAI_REPAIR_PILOT:-0}" != 1 ]]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/seal_publisher_sources.py"
  export MBZUAI_PUBLISHER_RECEIPTS="$MBZUAI_REPORT/repair-r2/publisher-receipts-final.json"
fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/repair_review.py" "${args[@]}"
export MBZUAI_REPAIR_PLAN="$MBZUAI_REPORT/repair-r2/repair-plan-$SLURM_JOB_ID.json"
cp "$MBZUAI_REPORT/repair-r2/repair-plan.json" "$MBZUAI_REPAIR_PLAN"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/census_build.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/home_departments_school.py" mbzuai
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" mbzuai --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage_gate.py" mbzuai 0 1 2 3 4 --json
export MBZUAI_REPAIR_RESULT="${MBZUAI_REPAIR_RESULT:-verification-$SLURM_JOB_ID}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/mbzuai-20261214/verify_repair.py"

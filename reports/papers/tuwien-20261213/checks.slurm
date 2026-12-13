#!/bin/bash
#SBATCH --job-name=tuwien-source-checks
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:50:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/tuwien-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_SNAPSHOT"
"$CS_ATLAS_PY" -m pytest tests > "${TU_REPORT:?}/tests-${SLURM_JOB_ID}.log" 2>&1
"$CS_ATLAS_ENV/atlas/bin/ruff" check . > "$TU_REPORT/lint-${SLURM_JOB_ID}.log" 2>&1
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/school_config.py" --check > "$TU_REPORT/charters-${SLURM_JOB_ID}.log" 2>&1
printf 'All source checks passed for %s\n' "$CS_ATLAS_SNAPSHOT_COMMIT"

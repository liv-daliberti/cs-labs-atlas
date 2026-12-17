#!/bin/bash
#SBATCH --job-name=cuhksz-private-inputs
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
set -euo pipefail
export TMPDIR="/dev/shm/cuhksz-code-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
mkdir -p "${CUHKSZ_RUN_DIR:?}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/overlay_root.py" cuhksz --out "${CUHKSZ_PRIVATE_ROOT:?}" --worktree "${CUHKSZ_WORKTREE:?}" --private
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/cuhksz-20261216/freeze_private_inputs.py"
echo 'Coherent private CUHK Shenzhen input preparation finished; canonical Stage3 inputs preserved.'

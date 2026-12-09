#!/bin/bash
#SBATCH --job-name=madison-usc-canonical-reconciliation
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/madison-usc-nanjing-20261209/canonical-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
SCHOOLS=(uwmadison usc)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/madison-usc-nanjing-20261209/canonical_rebuild.py" "$SCHOOL"

#!/bin/bash
#SBATCH --job-name=madison-usc-nanjing-freeze
#SBATCH --partition=all
#SBATCH --array=0-2
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/madison-usc-nanjing-20261209/prepare-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
SCHOOLS=(uwmadison usc nju)
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/madison-usc-nanjing-20261209/prepare.py" "${SCHOOLS[$SLURM_ARRAY_TASK_ID]}" --worktree "$CS_ATLAS_SNAPSHOT"

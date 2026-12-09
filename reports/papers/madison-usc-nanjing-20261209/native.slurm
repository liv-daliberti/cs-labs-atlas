#!/bin/bash
#SBATCH --job-name=madison-usc-native-reconcile
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/madison-usc-nanjing-20261209/native-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
SCHOOLS=(uwmadison usc)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
ROOT="$CS_ATLAS_SCRATCH/madison-usc-nanjing-20261209"
export CS_ATLAS_CODE="$ROOT/private-$SCHOOL"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/madison-usc-nanjing-20261209/repair_controls.py" "$SCHOOL" --snapshot "$CS_ATLAS_SNAPSHOT" --worktree "$SNAPSHOT_REPO"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" "$SCHOOL" --force
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" "$SCHOOL" --json "$ROOT/$SCHOOL-native-validation.json"

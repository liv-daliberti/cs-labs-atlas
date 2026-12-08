#!/bin/bash
#SBATCH --job-name=technion-finish-primary-searches
#SBATCH --partition=all
#SBATCH --array=0-2
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=00:40:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/technion-complete-discovery-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
export CS_ATLAS_CODE="$TASKROOT/private-technion"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
cd "$CS_ATLAS_CODE"
RESULT=0
timeout --kill-after=30s 35m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" discover technion --live-first --shard "$SLURM_ARRAY_TASK_ID" --of 3 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
echo "Checkpoint retained; merged per-lab completion is checked separately"

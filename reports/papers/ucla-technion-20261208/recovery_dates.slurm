#!/bin/bash
#SBATCH --job-name=ucla-technion-recovery-dates
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/recovery-dates-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
SCHOOLS=(ucla technion)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
export CS_ATLAS_CODE="$TASKROOT/private-$SCHOOL"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208/recovery_dates.py" "$SCHOOL"

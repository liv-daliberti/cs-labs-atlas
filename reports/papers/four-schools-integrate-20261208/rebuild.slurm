#!/bin/bash
#SBATCH --job-name=four-schools-reviewed-native
#SBATCH --partition=all
#SBATCH --array=0-3
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/four-schools-integrate-20261208/rebuild-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/four-schools-integrate-20261208"
SCHOOLS=(upenn uci ucla technion)
SCHOOL=${SCHOOLS[$SLURM_ARRAY_TASK_ID]}
export CS_ATLAS_CODE="$TASKROOT/private-$SCHOOL"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/census_build.py" "$SCHOOL"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" "$SCHOOL" --force
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" "$SCHOOL" --json "$TASKROOT/$SCHOOL-rebuild-validation.json"
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/four-schools-integrate-20261208/verify_rebuild.py" "$SCHOOL"

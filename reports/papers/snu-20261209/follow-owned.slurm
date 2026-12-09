#!/bin/bash
#SBATCH --job-name=snu-owned-profile-publication-links
#SBATCH --partition=all
#SBATCH --array=0-3
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:25:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/snu-papers-20261209/follow-%A_%a.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/snu-papers-20261209"
export CS_ATLAS_CODE="$TASKROOT/capture-$SLURM_ARRAY_TASK_ID"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
export SNU_CAPTURE_TARGETS=follow-url-approved.json
cd "$CS_ATLAS_CODE"
RESULT=0
timeout --kill-after=30s 20m "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/snu-20261209/capture_homepages.py" > "$TASKROOT/follow-capture-$SLURM_ARRAY_TASK_ID.log" 2>&1 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
printf 'Follow-link source checkpoint retained; no identity accepted automatically.\n'

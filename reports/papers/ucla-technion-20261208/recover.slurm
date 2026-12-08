#!/bin/bash
#SBATCH --job-name=ucla-technion-dblp-gaps
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/recover-%A_%a.log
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
export PYTHONPATH="$CS_ATLAS_TOOLS"
if [ -r "$HOME/.config/cs-atlas/openalex.env" ]; then set -a; source "$HOME/.config/cs-atlas/openalex.env"; set +a; fi
cd "$CS_ATLAS_CODE"
RESULT=0
timeout --kill-after=30s 48m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/dblp_recover.py" "$SCHOOL" --workers 2 > "$TASKROOT/$SCHOOL-dblp-gap-recover.log" 2>&1 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
DBLP_RECOVER_NO_EE=1 "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/dblp_recover.py" write "$SCHOOL" > "$TASKROOT/$SCHOOL-dblp-gap-write.log" 2>&1
echo "DONE $SCHOOL $(date -u +%FT%TZ); interrupted stages retain all committed tries"

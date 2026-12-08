#!/bin/bash
#SBATCH --job-name=ucla-technion-author-works
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:55:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/authorworks-%A_%a.log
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
export OPENALEX_FLOOR=6000
cd "$CS_ATLAS_CODE"
RESULT=0
timeout --kill-after=30s 48m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works "$SCHOOL" --snapshot-cutoff 2026-10-14 --source-cache "$TASKROOT/$SCHOOL-authorworks-source.sqlite" > "$TASKROOT/$SCHOOL-authorworks-api.log" 2>&1 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
echo "DONE $SCHOOL $(date -u +%FT%TZ); inspect completed queries, API credit floor and held newer/undated source records"

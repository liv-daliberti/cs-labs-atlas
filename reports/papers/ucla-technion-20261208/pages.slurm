#!/bin/bash
#SBATCH --job-name=ucla-technion-publication-pages
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/pages-%A_%a.log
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
cd "$CS_ATLAS_CODE"
bounded() {
 local LIMIT=$1
 shift
 local RESULT=0
 timeout --kill-after=30s "$LIMIT" "$@" || RESULT=$?
 case "$RESULT" in
  0) return 0 ;;
  124|137) echo "Checkpoint retained after bounded stage: $*"; return 0 ;;
  *) return "$RESULT" ;;
 esac
}
bounded 15m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" discover "$SCHOOL" --live-first > "$TASKROOT/$SCHOOL-pages-discover.log" 2>&1
# The prefetch read the baseline PI identities. Revisit negative/profile-only
# results now that the native frame exposes full DBLP homepage identifiers.
bounded 25m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" discover "$SCHOOL" --live-first --redo-unrecorded > "$TASKROOT/$SCHOOL-pages-expanded-discover.log" 2>&1
bounded 10m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" recover "$SCHOOL" --title-credits 300 > "$TASKROOT/$SCHOOL-pages-recover.log" 2>&1
bounded 7m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" audit "$SCHOOL" > "$TASKROOT/$SCHOOL-pages-audit.log" 2>&1
"$CS_ATLAS_PY" "$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208/audit.py" "$SCHOOL" --out "$TASKROOT/pages"
echo "DONE $SCHOOL $(date -u +%FT%TZ); page additions remain proposals pending review"

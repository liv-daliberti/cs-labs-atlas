#!/bin/bash
#SBATCH --job-name=ucla-technion-native-trials
#SBATCH --partition=all
#SBATCH --array=0-1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/native-%A_%a.log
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
REPORT="$CS_ATLAS_SNAPSHOT/reports/papers/ucla-technion-20261208"
"$CS_ATLAS_PY" "$REPORT/apply_auto.py" "$SCHOOL" --selection "$TASKROOT/$SCHOOL-auto-selection.json"
"$CS_ATLAS_PY" -u "$REPORT/wire_identity.py" "$SCHOOL"
"$CS_ATLAS_PY" "$REPORT/preflight.py" "$SCHOOL"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/incremental_build.py" "$SCHOOL" --force > "$TASKROOT/$SCHOOL-build.log" 2>&1
"$CS_ATLAS_PY" "$REPORT/check_native.py" "$SCHOOL"
"$CS_ATLAS_PY" "$REPORT/audit.py" "$SCHOOL" --out "$TASKROOT/first-build"
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/validate.py" "$SCHOOL" --json "$TASKROOT/first-build/$SCHOOL-validation.json"
"$CS_ATLAS_PY" "$REPORT/conservation.py" "$SCHOOL" --out "$TASKROOT/first-build"
"$CS_ATLAS_PY" "$REPORT/checkpoint.py" "$SCHOOL" --stage first
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works "$SCHOOL" --from-snapshot > "$TASKROOT/$SCHOOL-pi-works.log" 2>&1
echo "DONE $SCHOOL $(date -u +%FT%TZ); inspect native schema, conservation and actual identity uptake"

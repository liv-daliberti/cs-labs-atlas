#!/bin/bash
#SBATCH --job-name=technion-finish-publication-audit
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:25:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/technion-complete-pages-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
export CS_ATLAS_CODE="$TASKROOT/private-technion"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
export PYTHONPATH="$CS_ATLAS_TOOLS"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" - <<'PY'
import shutil
import atlas_paths as P
import discovery_marker as D
out=P.SCRATCH/'ucla-technion-papers-20261208/technion-discovery-completion-shards'
out.mkdir(exist_ok=True)
for source in D.record_files('technion'):
    if source.exists():shutil.copy2(source,out/source.name)
PY
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" discover-merge technion
"$CS_ATLAS_PY" "$CS_ATLAS_TOOLS/discovery_marker.py" technion merged
RESULT=0
timeout --kill-after=30s 15m "$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" recover technion --title-credits 300 > "$TASKROOT/technion-complete-pages-recover.log" 2>&1 || RESULT=$?
case "$RESULT" in 0|124|137) ;; *) exit "$RESULT" ;; esac
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/labpage_audit.py" audit technion > "$TASKROOT/technion-complete-pages-audit.log" 2>&1

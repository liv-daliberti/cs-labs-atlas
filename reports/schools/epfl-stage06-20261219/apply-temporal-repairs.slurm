#!/bin/bash
#SBATCH --job-name=epfl-temporal-store
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:45:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?committed worktree required}"
export EPFL_REPAIR_EXPORT_ROOT="$SNAPSHOT_REPO"
export CS_ATLAS_CODE="$SNAPSHOT_REPO"
export CS_ATLAS_SCHOOL_CONFIGS="$SNAPSHOT_REPO/schools"
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
export EPFL_REPAIR_REPORT_ROOT="$CS_ATLAS_SNAPSHOT/reports/schools/epfl-stage06-20261219"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$EPFL_REPAIR_REPORT_ROOT/apply-temporal-repairs.py"

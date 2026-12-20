#!/bin/bash
#SBATCH --job-name=epfl-source-store
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:45:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?committed worktree required}"
: "${EPFL_REPAIR_PROPOSAL:?exact approved proposal filename required}"
: "${EPFL_REPAIR_REVIEW:?exact independent approval filename required}"
: "${EPFL_REPAIR_RECEIPT_STEM:?new application receipt stem required}"
export EPFL_REPAIR_EXPORT_ROOT="$SNAPSHOT_REPO"
export CS_ATLAS_CODE="$SNAPSHOT_REPO"
export CS_ATLAS_SCHOOL_CONFIGS="$SNAPSHOT_REPO/schools"
unset CS_ATLAS_EVIDENCE_DIR
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
export EPFL_REPAIR_REPORT_ROOT="$CS_ATLAS_SNAPSHOT/reports/schools/epfl-stage06-20261219"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u \
  "$EPFL_REPAIR_REPORT_ROOT/apply-consolidated-source-repairs.py" \
  --proposal "$EPFL_REPAIR_PROPOSAL" --review "$EPFL_REPAIR_REVIEW" \
  --receipt-stem "$EPFL_REPAIR_RECEIPT_STEM"

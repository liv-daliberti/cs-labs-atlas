#!/bin/bash
#SBATCH --job-name=epfl-card-inventory
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?committed worktree required}"
: "${EPFL_CANDIDATE_ROOT:?private candidate required}"
export CS_ATLAS_CODE="$EPFL_CANDIDATE_ROOT"
export CS_ATLAS_SCHOOLS_TREE="$EPFL_CANDIDATE_ROOT/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/epfl-stage06-20261219/inventory-current-person-cards.v2.py"

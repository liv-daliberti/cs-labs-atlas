#!/bin/bash
#SBATCH --job-name=epfl-virtual-gather
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${EPFL_CANDIDATE_ROOT:?private candidate root required}"
: "${EPFL_VIRTUAL_PROPOSAL:?frozen proposal filename required}"
: "${EPFL_VIRTUAL_OUTPUT:?new private output required}"
: "${SNAPSHOT_REPO:?committed worktree required}"
export CS_ATLAS_CODE="$EPFL_CANDIDATE_ROOT"
export CS_ATLAS_WORK="$EPFL_CANDIDATE_ROOT"
export CS_ATLAS_HIERARCHY="$EPFL_CANDIDATE_ROOT/hierarchy"
export CS_ATLAS_CENSUS="$EPFL_CANDIDATE_ROOT/census"
export CS_ATLAS_PERIODS="$EPFL_CANDIDATE_ROOT/periods"
export CS_ATLAS_LISTINGS="$EPFL_CANDIDATE_ROOT/listings"
export CS_ATLAS_CAPTURES="$EPFL_CANDIDATE_ROOT/captures"
export CS_ATLAS_SCHOOLS_TREE="$EPFL_CANDIDATE_ROOT/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u \
  "$CS_ATLAS_SNAPSHOT/reports/schools/epfl-stage06-20261219/replay-full-gather-source-repairs.py" \
  --proposal "$CS_ATLAS_SNAPSHOT/reports/schools/epfl-stage06-20261219/$EPFL_VIRTUAL_PROPOSAL" \
  --output "$EPFL_VIRTUAL_OUTPUT"

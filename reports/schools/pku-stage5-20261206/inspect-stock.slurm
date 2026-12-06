#!/bin/bash
#SBATCH --job-name=pku-stock-originals
#SBATCH --cpus-per-task=2
#SBATCH --mem=20G
#SBATCH --time=00:45:00
#SBATCH --exclude=node302
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/worktrees/pku-stage5-20261206
export SNAPSHOT_REPO
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
PKU_PRIVATE="$CS_ATLAS_SCRATCH/stage5-pku-20261206/protocol-refresh/overlay"
export CS_ATLAS_CODE="$PKU_PRIVATE" CS_ATLAS_WORK="$PKU_PRIVATE"
export CS_ATLAS_HIERARCHY="$PKU_PRIVATE/hierarchy" CS_ATLAS_SCHOOLS_TREE="$PKU_PRIVATE/school-data"
export CS_ATLAS_CENSUS="$PKU_PRIVATE/census" CS_ATLAS_LISTINGS="$PKU_PRIVATE/listings"
export CS_ATLAS_PERIODS="$PKU_PRIVATE/periods" CS_ATLAS_CAPTURES="$PKU_PRIVATE/captures"
"$CS_ATLAS_PY" -u "$(dirname "$CS_ATLAS_TOOLS")/reports/schools/pku-stage5-20261206/inspect_stock.py"

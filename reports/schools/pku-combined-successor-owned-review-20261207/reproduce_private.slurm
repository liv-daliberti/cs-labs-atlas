#!/bin/bash
#SBATCH --job-name=pku19-independent
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206/paths.sh
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PKU_REVIEW_SCRATCH="$CS_ATLAS_SCRATCH/stage5-pku-combined-successor-independent-20261207"
export CS_ATLAS_CODE="$PKU_REVIEW_SCRATCH/overlay"
export CS_ATLAS_WORK="$CS_ATLAS_CODE"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
sha256sum --check "$PKU_REVIEW_SCRATCH/reproduce-script.sha256"
"$CS_ATLAS_PY" -I "$PKU_REVIEW_SCRATCH/reproduce_private.py" --record

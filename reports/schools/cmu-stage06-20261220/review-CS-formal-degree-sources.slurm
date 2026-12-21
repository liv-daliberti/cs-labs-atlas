#!/bin/bash
#SBATCH --job-name=cmu-CS-formal-review
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:20:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_CANDIDATE_ROOT:?}"
: "${CMU_CS_FORMAL_OUT:?}"
export CS_ATLAS_CODE="$CMU_CANDIDATE_ROOT"
export CS_ATLAS_WORK="$CS_ATLAS_CODE"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$SNAPSHOT_REPO/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/review-CS-formal-degree-sources.py" --out "$CMU_CS_FORMAL_OUT"

# Source from this task worktree to select the private Cambridge candidate.
task_checkout=$(git rev-parse --show-toplevel)
. "$task_checkout/paths.sh"
export CS_ATLAS_CODE="$CS_ATLAS_SCRATCH/cambridge-stage3-stage5-20261129/cambridge-overlay"
export CS_ATLAS_WORK="$CS_ATLAS_CODE"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
export CS_ATLAS_TOOLS="$task_checkout/tools"
export CS_ATLAS_SCHOOL_CONFIGS="$task_checkout/schools"
export CS_WEBSITES_DIR="$CS_ATLAS_SCRATCH/cambridge-stage3-stage5-20261129/site-fetch"
export ATLAS_SESSION=codex-cambridge-stage3-stage5-1129

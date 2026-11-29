# Source from the task worktree: . reports/.../candidate-env.sh purdue|vt
# Pin every data slot: inherited paths.sh values must not escape the candidate.
task_school=${1:?supply purdue or vt}
case "$task_school" in purdue|vt) ;; *) return 2 ;; esac
task_checkout=$(git rev-parse --show-toplevel)
. "$task_checkout/paths.sh"
export CS_ATLAS_CODE="$CS_ATLAS_SCRATCH/purdue-vt-stage3-20261129/$task_school-overlay"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
export CS_ATLAS_TOOLS="$task_checkout/tools"
export CS_ATLAS_SCHOOL_CONFIGS="$task_checkout/schools"
export CS_WEBSITES_DIR="$CS_ATLAS_SCRATCH/purdue-vt-stage3-20261129/site-fetch"
export ATLAS_SESSION=codex-purdue-vt-stage3-1129

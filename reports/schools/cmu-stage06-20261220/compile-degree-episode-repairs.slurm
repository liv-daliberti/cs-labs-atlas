#!/bin/bash
#SBATCH --job-name=cmu-degree-proposal
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:25:00
#SBATCH --exclude=node302,node014,node805,node807,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_CANDIDATE_ROOT:?}"
: "${CMU_DEGREE_PROPOSAL_OUT:?}"
export CS_ATLAS_CODE="$CMU_CANDIDATE_ROOT"
export CS_ATLAS_WORK="$CS_ATLAS_CODE"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$CS_ATLAS_CODE/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
CMU_REPAIR_BASE="$(dirname "$CMU_CANDIDATE_ROOT")"
CMU_SOURCE_FACTS="$SNAPSHOT_REPO/reports/schools/cmu-stage06-20261220/degree-episode-source-facts.v1.json"
cmp -s "$CMU_SOURCE_FACTS" "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/degree-episode-source-facts.v1.json"
CMU_EPISODE_ARGS=()
while IFS= read -r CMU_FACT_PATH; do
  if [[ -n "$CMU_FACT_PATH" ]]; then CMU_EPISODE_ARGS+=(--episode-facts "$CMU_FACT_PATH"); fi
done <<< "${CMU_EPISODE_FACTS:-}"
if [[ -n "${CMU_PENDING_DISPOSITIONS:-}" ]]; then
  CMU_EPISODE_ARGS+=(--pending-dispositions "$CMU_PENDING_DISPOSITIONS")
fi
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/compile-degree-episode-repairs.py" \
  --inventory "$CMU_REPAIR_BASE/degree-episode-source-inventory.v1.json" \
  --metadata "$CMU_REPAIR_BASE/degree-independent-machine-facts.v1.json" \
  --source-facts "$CMU_SOURCE_FACTS" \
  --guards "$CMU_REPAIR_BASE/student-repair-validation-guards.v2.json" \
  --out "$CMU_DEGREE_PROPOSAL_OUT" "${CMU_EPISODE_ARGS[@]}"
if [[ -n "${CMU_DEGREE_PREVIEW_OUT:-}" ]]; then
  PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/preview-degree-episode-repairs.py" \
    --proposal "$CMU_DEGREE_PROPOSAL_OUT" --out "$CMU_DEGREE_PREVIEW_OUT"
fi

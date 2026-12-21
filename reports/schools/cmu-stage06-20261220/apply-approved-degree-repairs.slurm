#!/bin/bash
#SBATCH --job-name=cmu-degree-apply
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:25:00
#SBATCH --exclude=node302,node014,node805,node807,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_CANDIDATE_ROOT:?}"
: "${CMU_DEGREE_PROPOSAL_FILE:?}"
: "${CMU_DEGREE_APPROVAL_FILE:?}"
: "${CMU_DEGREE_PREVIEW_FILE:?}"
: "${CMU_DEGREE_APPLICATION_OUT:?}"
# Scientific writes use the authoritative store, never the private audit clone.
unset CS_ATLAS_EVIDENCE_DIR
unset CS_ATLAS_CODE CS_ATLAS_WORK CS_ATLAS_HIERARCHY CS_ATLAS_CENSUS
unset CS_ATLAS_PERIODS CS_ATLAS_LISTINGS CS_ATLAS_CAPTURES CS_ATLAS_SCHOOLS_TREE
unset CS_ATLAS_SCHOOL_CONFIGS
. "$SNAPSHOT_REPO/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/apply-approved-degree-repairs.py" \
  --proposal "$CMU_DEGREE_PROPOSAL_FILE" --approval "$CMU_DEGREE_APPROVAL_FILE" \
  --preview "$CMU_DEGREE_PREVIEW_FILE" --checkout "$SNAPSHOT_REPO" \
  --candidate "$CMU_CANDIDATE_ROOT" --out "$CMU_DEGREE_APPLICATION_OUT"

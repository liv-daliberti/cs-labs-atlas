#!/bin/bash
#SBATCH --job-name=cmu-pool-apply
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_REPORT_ROOT:?}"
: "${CMU_POOL_APPROVAL:?}"
: "${CMU_POOL_SAMPLE_REVIEW:?}"
: "${CMU_POOL_SCRATCH:?}"
. "$CS_ATLAS_CODE/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$SNAPSHOT_REPO"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/apply-approved-pool.py" \
    --proposal "$CMU_REPORT_ROOT/proposed-student-pool-repairs.v2.json" \
    --approval "$CMU_POOL_APPROVAL" --sample-review "$CMU_POOL_SAMPLE_REVIEW" \
    --preview "$CMU_POOL_SCRATCH/pool-full-gather-preview.v2.json" \
    --out "$CMU_POOL_SCRATCH/student-pool-application-receipt.v2.json"

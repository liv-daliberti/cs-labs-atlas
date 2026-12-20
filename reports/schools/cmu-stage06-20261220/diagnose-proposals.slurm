#!/bin/bash
#SBATCH --job-name=cmu-s6-diagnosis
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_DIAG_OUT:?}"
export CS_ATLAS_CODE=/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220/candidate
. "$CS_ATLAS_CODE/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/diagnose-proposals.py"

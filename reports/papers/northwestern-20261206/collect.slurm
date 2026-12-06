#!/bin/bash
#SBATCH --job-name=northwestern-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${NORTHWESTERN_REPORT:?}"
mkdir -p "$NORTHWESTERN_REPORT"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261206/collect.py" "$NORTHWESTERN_REPORT/collect.py" ${NORTHWESTERN_REUSE_DBLP:+--reuse-dblp}
cp "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261206/name-aliases.json" "$NORTHWESTERN_REPORT/name-aliases.json"
"$CS_ATLAS_PY" -u "$NORTHWESTERN_REPORT/collect.py" ${NORTHWESTERN_REUSE_DBLP:+--reuse-dblp}

#!/bin/bash
#SBATCH --job-name=tau-papers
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
: "${TAU_REPORT:?}"
mkdir -p "$TAU_REPORT"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/collect.py" "$TAU_REPORT/collect.py"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/name-aliases.json" "$TAU_REPORT/name-aliases.json"
"$CS_ATLAS_PY" -u "$TAU_REPORT/collect.py" ${TAU_REUSE_DBLP:+--reuse-dblp}

#!/bin/bash
#SBATCH --job-name=easywins-table-all
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=3
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/easy-wins-1to10-1126/final-table/refresh-%j.log
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh
export TMPDIR=/dev/shm/easywins-table-${SLURM_JOB_ID}
mkdir -p "$TMPDIR"
trap 'rm -rf "$TMPDIR"' EXIT
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS${PYTHONPATH:+:$PYTHONPATH}"
export ATLAS_PROGRESS_OUT_DIR="$CS_ATLAS_CODE/reports/schools/easy-wins-20261126"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/easy-wins-20261126/refresh_all.py" --out-dir "$ATLAS_PROGRESS_OUT_DIR" --resume
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/easy-wins-20261126/render.py"

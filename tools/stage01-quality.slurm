#!/bin/bash
#SBATCH --job-name=stage01-quality
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
. "$SLURM_SUBMIT_DIR/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_CODE"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/stage01_quality.py" --first 100 --replay --out "${STAGE01_OUT:?set STAGE01_OUT}"

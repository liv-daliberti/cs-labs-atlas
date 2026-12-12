#!/bin/bash
#SBATCH --job-name=michigan-dblp-cache
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=10G
#SBATCH --time=00:20:00
set -euo pipefail
. /n/fs/resemble/homogenizing-science/worktrees/michigan-stage5-close-20261209/paths.sh
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
report_tools="$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209"
cache_out="$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/cache-${SLURM_JOB_ID}"
"$CS_ATLAS_PY" -I -u "$report_tools/materialize_dblp.py" --code-root "$CS_ATLAS_TOOLS/.." --index-dir "$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/source-index-32795555" --out "$cache_out" "$@"
"$CS_ATLAS_PY" -I -u "$report_tools/cache_preservation.py" --receipt "$cache_out/receipt.json"

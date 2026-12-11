#!/bin/bash
#SBATCH --job-name=mi-retained-cache-seal
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/cache-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=10G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cache_out="$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/michigan-title-repair/cache-${SLURM_JOB_ID}"
helpers="$CS_ATLAS_TOOLS/../reports/schools/michigan-stage5-close-20261209"
"$CS_ATLAS_PY" -I -u "$helpers/materialize_dblp.py" --code-root "$CS_ATLAS_TOOLS/.." \
  --index-dir "$CS_ATLAS_SCRATCH/michigan-stage5-close-20261209/source-index-32795555" \
  --out "$cache_out" "$@"
"$CS_ATLAS_PY" -I -u "$helpers/cache_preservation.py" --receipt "$cache_out/receipt.json"

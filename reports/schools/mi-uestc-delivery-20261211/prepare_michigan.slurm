#!/bin/bash
#SBATCH --job-name=mi-reviewed-title-plan
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/prepare-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=10G
#SBATCH --time=00:20:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/mi-uestc-delivery-20261211/prepare_michigan.py" "$@"

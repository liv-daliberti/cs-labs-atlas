#!/bin/bash
#SBATCH --job-name=uestc-finite-native
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/uestc/finite-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:35:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/mi-uestc-delivery-20261211/uestc/replay_finite_candidate.py"

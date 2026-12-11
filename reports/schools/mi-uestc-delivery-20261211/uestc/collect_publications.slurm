#!/bin/bash
#SBATCH --job-name=uestc-owned-pubs
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/mi-uestc-delivery-20261211/uestc/pubs-%j.log
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808,node806
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/mi-uestc-delivery-20261211/uestc/collect_publications.py" \
  --board "$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/uestc/sources-v1/source-board.json" \
  --output "$CS_ATLAS_SCRATCH/mi-uestc-delivery-20261211/uestc/publications-v1"

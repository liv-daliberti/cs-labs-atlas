#!/bin/bash
#SBATCH --job-name=vt-final-reviewed-pdfs
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:59:00
#SBATCH --output=fulltext-push/logs/vt-final-reviewed-pdfs-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh"
export COPY_QUALITY_CACHE_DIR="$CS_ATLAS_SCRATCH/purdue-vt-stage3-20261129/copy-review/vt-five-pdf-fetch/quality-cache"
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_FULLTEXT_PUSH/../reports/schools/purdue-vt-stage3-20261129/copy-review/apply-five-vt-pdfs.py"

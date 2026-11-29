#!/bin/bash
# Import only the three independently reviewed exact-target local PDF proposals.
#SBATCH --job-name=purdue-vt-copy-import
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:59:00
#SBATCH --output=fulltext-push/logs/purdue-vt-copy-import-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh"
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh"
export LR_SCHOOLS="purdue vt"
export CS_ATLAS_FT_LOCAL_REUSE="${RECOVERY_INVENTORY:?set private inventory directory}"
export COPY_QUALITY_CACHE_DIR="$CS_ATLAS_FT_LOCAL_REUSE/quality-cache"
mkdir -p "$COPY_QUALITY_CACHE_DIR"
cd "$CS_ATLAS_FULLTEXT_PUSH/local-reuse"
"$CS_ATLAS_PY" -I -u reuse_import.py import
for task_school in purdue vt; do
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/lab_paper_copies.py" "$task_school"
done

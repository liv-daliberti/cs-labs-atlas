#!/bin/bash
# Reclassify access holds using the existing bounded retry rules, then measure.
# Source policy failures remain closed; candidates never count as local files.
#SBATCH --job-name=purdue-vt-copy-recovery
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:59:00
#SBATCH --output=fulltext-push/logs/purdue-vt-copy-recovery-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh"
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh"
: "${SCHOOL:?set SCHOOL}"
cd "$CS_ATLAS_FULLTEXT_PUSH"
"$CS_ATLAS_PY" -I -u review_access.py classify "$SCHOOL"
"$CS_ATLAS_PY" -I -u review_access.py apply "$SCHOOL"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/lab_paper_copies.py" "$SCHOOL"

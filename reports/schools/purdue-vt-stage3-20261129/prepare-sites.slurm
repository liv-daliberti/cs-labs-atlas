#!/bin/bash
# Fetch only the explicit reviewed source leads in this task's private queue.
#SBATCH --job-name=purdue-vt-site-sources
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:59:00
#SBATCH --output=hierarchy/logs/purdue-vt-site-sources-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
: "${SCHOOL:?set SCHOOL}" "${CS_WEBSITES_DIR:?set private source queue directory}"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/person_fetch.py" "$SCHOOL" --workers 4 --deadline 2700

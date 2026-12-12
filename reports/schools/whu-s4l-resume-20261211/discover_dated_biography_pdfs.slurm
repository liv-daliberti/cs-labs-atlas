#!/bin/bash
#SBATCH --job-name=whu-local-bio-leads
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
set -euo pipefail
. "${ATLAS_TASK_SOURCE_ROOT:?}/paths.sh"
export SNAPSHOT_REPO="$ATLAS_TASK_SOURCE_ROOT"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/whu-s4l-resume-20261211/job-code-${SLURM_JOB_ID}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/../reports/schools/whu-s4l-resume-20261211/discover_dated_biography_pdfs.py"

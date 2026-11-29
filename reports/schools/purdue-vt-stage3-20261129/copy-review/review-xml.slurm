#!/bin/bash
# Review substantive same-DOI XML sources; never place objects or write catalogs.
#SBATCH --job-name=purdue-vt-xml-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:59:00
#SBATCH --signal=B:USR1@900
#SBATCH --output=fulltext-push/logs/purdue-vt-xml-review-%j.out
set -u
. "${CS_ATLAS_CODE:-$SLURM_SUBMIT_DIR}/paths.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/loop_job.sh" || exit 1
export XML_REVIEW_DATA="${XML_REVIEW_DATA:?set private XML_REVIEW_DATA directory}"
export COPY_QUALITY_CACHE_DIR="$XML_REVIEW_DATA/quality-cache"
mkdir -p "$COPY_QUALITY_CACHE_DIR" || exit 1
export XML_REVIEW_SCRIPT="${XML_REVIEW_SCRIPT:-$SLURM_SUBMIT_DIR/reports/schools/purdue-vt-stage3-20261129/copy-review/review-xml.slurm}"
RESTART_LOG="$XML_REVIEW_DATA/restarts.jsonl"
run_restartable "$XML_REVIEW_SCRIPT" -- "$CS_ATLAS_PY" -I -u "${CS_ATLAS_FULLTEXT_PUSH%/fulltext-push}/reports/schools/purdue-vt-stage3-20261129/copy-review/review-xml.py"

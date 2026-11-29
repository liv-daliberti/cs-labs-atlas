#!/bin/bash
# Unchanged identity rule and primary DOI/arXiv evidence; manual review still required.
#SBATCH --job-name=purdue-vt-oai-identities
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:59:00
#SBATCH --signal=B:USR1@900
#SBATCH --output=fulltext-push/logs/purdue-vt-oai-identities-%j.out
set -u
. "${CS_ATLAS_CODE:-$SLURM_SUBMIT_DIR}/paths.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/loop_job.sh" || exit 1
export OAI_IDENTITY_DATA="${OAI_IDENTITY_DATA:?set private OAI_IDENTITY_DATA directory}"
export SOURCE_PDF_REVIEW="${SOURCE_PDF_REVIEW:?set prior source PDF review directory}"
export COPY_QUALITY_CACHE_DIR="$OAI_IDENTITY_DATA/quality-cache"
mkdir -p "$COPY_QUALITY_CACHE_DIR" || exit 1
export OAI_IDENTITY_SCRIPT="${OAI_IDENTITY_SCRIPT:-$SLURM_SUBMIT_DIR/reports/schools/purdue-vt-stage3-20261129/copy-review/review-oai-identities.slurm}"
RESTART_LOG="$OAI_IDENTITY_DATA/restarts.jsonl"
run_restartable "$OAI_IDENTITY_SCRIPT" -- "$CS_ATLAS_PY" -I -u "${CS_ATLAS_FULLTEXT_PUSH%/fulltext-push}/reports/schools/purdue-vt-stage3-20261129/copy-review/review-oai-identities.py"

#!/bin/bash
# I2 figure extraction + embedding, one shard per array task (A5000). sbatch --array=0-7 --export=ALL,NAME=pool,OF=8 ai-writing/labrel/figid.slurm
#SBATCH --job-name=figid
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node206
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --output=ai-writing/logs/figid-%A_%a.out
set -uo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
export SNAPSHOT_REPO="${SNAPSHOT_REPO:-${SLURM_SUBMIT_DIR:?}}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1
export TRITON_CACHE_DIR=${TMPDIR:-/tmp}/triton-$USER-$SLURM_JOB_ID; mkdir -p $TRITON_CACHE_DIR
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export OMP_NUM_THREADS=1
cd "$CS_ATLAS_AI_WRITING/labrel"
$CS_ATLAS_ENV_PY -u figid_extract.py --name "${NAME:-pool}" --shard "${SLURM_ARRAY_TASK_ID:-0}" --of "${OF:-1}" --budget 2900 --procs 7

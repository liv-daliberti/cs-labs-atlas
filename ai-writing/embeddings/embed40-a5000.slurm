#!/bin/bash
# One 59-minute embed.py task on a shared-pool RTX A5000 (owner 2026-11-30: whole-paper embeddings for the 40 schools). Same code and budget
# scale as embed-a5000.slurm; under an hour the cluster routes it through the shared pool. Chains (afterany) per shard; done work is skipped.
#   MODEL=nomic_v15 KIND=fulltext SHARD=9 OF=12 sbatch embed40-a5000.slurm
#SBATCH --job-name=emb40-a5000
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
set -euo pipefail
. "${CS_ATLAS_CODE:-/n/fs/resemble/homogenizing-science/code}/paths.sh" || exit 1
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=true EMB_BUDGET_SCALE=${EMB_BUDGET_SCALE:-2}
cd "$CS_ATLAS_AI_WRITING/embeddings"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
$CS_ATLAS_ENV_PY -u embed.py run --model "${MODEL:?}" --kind "${KIND:?}" --shard "${SHARD:-0}" --of "${OF:-1}" --budget "${EMB_BUDGET:-3150}"

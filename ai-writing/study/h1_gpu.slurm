#!/bin/bash
# H1 GPU runner: sbatch [opts] h1_gpu.slurm embed|knn ...   one A5000, 59 minutes, resumable
#SBATCH --job-name=h1-gpu
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node206
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201/logs/%x-%A_%a.out
set -euo pipefail
. "${CS_ATLAS_CODE:-/n/fs/resemble/homogenizing-science/code}/paths.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1 TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID} OMP_NUM_THREADS=6
HERE=/n/fs/resemble/homogenizing-science/worktrees/h1-dlwave-1201/ai-writing
H1=/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201
export CS_ATLAS_EMBEDDINGS=$H1/emb PYTHONPATH="$HERE/../tools:$HERE/embeddings:$HERE/study"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
case "${1:?embed|knn}" in
  embed) cd "$HERE/embeddings"; $CS_ATLAS_ENV_PY -u embed.py run --model specter2_proximity --kind abstract --shard "${SLURM_ARRAY_TASK_ID:-0}" --of "${H1_NSH:?}" --budget ${H1_BUDGET:-3000} ;;
  knn) shift; cd "$HERE/study"; $CS_ATLAS_ENV_PY -u h1_knn.py "$@" ;;
esac

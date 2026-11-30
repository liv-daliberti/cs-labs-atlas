#!/bin/bash
# dose_score.py abstract over WORK/absfill/emb/texts.sqlite: v1 abstract detector (p_v1) + v2 paragraph model, the field-300 detect step on the lab papers
# that had no abstract score. One A5000 (the card the detectors were calibrated on, bf16). Array task = shard of ABS_NSH.
#SBATCH --job-name=e32-absfill-gpu
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-20261123/logs/absfill-gpu-%A_%a.out
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID}
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-${E32_BASE:-20261123}/absfill
export CS_ATLAS_EMBEDDINGS=$W/emb CS_ATLAS_AI_SCORES=$W/ai
HERE="${E32_HERE:-/n/fs/resemble/homogenizing-science/code/ai-writing/entropy32}"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd "$HERE/../dose"
$CS_ATLAS_ENV_PY -u dose_score.py abstract --shard "${SLURM_ARRAY_TASK_ID:-0}" --nshards "${ABS_NSH:?shards}" --tag "absfill${ABS_ROUND:+-$ABS_ROUND}"

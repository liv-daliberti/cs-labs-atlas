#!/bin/bash
# X3 GPU tasks (59 min): sbatch --gres=gpu:a5000:1 (or a6000) --export=ALL,CMD="target_rewrite.py run --shard 0 --of 4" target_gpu.slurm
#SBATCH --job-name=x3-gpu
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/target/logs/gpu-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
source /n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/env.sh
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_USE_V1=0
export TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID} TMPDIR=/tmp/x3gpu-${SLURM_JOB_ID}; mkdir -p $TMPDIR; trap 'rm -rf $TMPDIR $TRITON_CACHE_DIR' EXIT
cd /n/fs/resemble/homogenizing-science/worktrees/x3-target-1201/ai-writing/labrel
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1)
[ "${used:-0}" -lt 2000 ] || { echo "{\"refused_gpu\": \"$(hostname)\", \"used_mib\": $used}"; exit 3; }
$CS_ATLAS_ENV_PY -u $CMD

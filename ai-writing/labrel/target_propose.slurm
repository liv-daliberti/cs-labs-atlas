#!/bin/bash
# X3 (d): Qwen2.5-14B-Instruct proposals on one A6000 (checks as sum_gpu.slurm). MODE=cond|generic [PILOT=50] SHARD=i OF=n sbatch target_propose.slurm. Resumable; exit 75 not used.
#SBATCH --job-name=x3-prop
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:a6000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/target/logs/prop-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
source /n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/env.sh
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_USE_V1=0
export TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID} TMPDIR=/tmp/x3prop-${SLURM_JOB_ID}; mkdir -p $TMPDIR; trap 'rm -rf $TMPDIR $TRITON_CACHE_DIR' EXIT
cd /n/fs/resemble/homogenizing-science/worktrees/x3-target-1201/ai-writing/labrel
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1)
[ "${used:-0}" -lt 2000 ] || { echo "{\"refused_gpu\": \"$(hostname)\", \"used_mib\": $used}"; exit 3; }
$CS_ATLAS_ENV_PY -u target_propose.py run --mode "${MODE:-cond}" ${PILOT:+--pilot $PILOT} --budget "${PROP_BUDGET:-2300}" --shard "${SHARD:-0}" --of "${OF:-1}"

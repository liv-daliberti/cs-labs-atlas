#!/bin/bash
# One 59-minute task of rewrite.py run on a shared-pool RTX A5000 (owner 2026-11-30: the 40-school rewrite). Same model, prompt, greedy decoding and
# cleaning as rewrite.slurm; only where it runs differs. Chains of these per shard (afterany) resume where the last stopped (rows committed per chunk).
#   STYLE=polish OF=6 SHARD=0 sbatch rewrite40.slurm
#SBATCH --job-name=allai-rw40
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
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false VLLM_USE_V1=0 PYTHONDONTWRITEBYTECODE=1
_t=/tmp; [ "$(df --output=avail -k /tmp | tail -1)" -gt 5000000 ] || _t=/dev/shm
export TMPDIR=$_t/allai_${SLURM_JOB_ID}; mkdir -p $TMPDIR; trap 'rm -rf $TMPDIR; snapshot_remove' EXIT
cd "$CS_ATLAS_AI_WRITING/allai"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
$CS_ATLAS_ENV_PY -u rewrite.py run --style "${STYLE:-polish}" --shard "${SHARD:-0}" --of "${OF:-6}" --budget "${RW_BUDGET:-3000}"

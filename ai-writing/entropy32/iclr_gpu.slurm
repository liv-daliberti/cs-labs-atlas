#!/bin/bash
# e32.py gpu (detector v3 on every main/appendix passage + SPECTER2 base on the main body) for one ICLR chunk: iclr_or.py gpu <chunk>. Same card, same settings as e32_gpu.slurm.
#SBATCH --job-name=iclr-gpu
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201/logs/gpu-%A_%a.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/code
export CS_ATLAS_SNAPSHOT_COMMIT=${CS_ATLAS_SNAPSHOT_COMMIT:-$(cat /n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201/CODE_COMMIT)}
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID}
cd "$CS_ATLAS_AI_WRITING/entropy32"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
$CS_ATLAS_ENV_PY -u iclr_or.py gpu "$SLURM_ARRAY_TASK_ID" --budget 3100

#!/bin/bash
# X3: stream one chunk (20 parts) of the OpenAlex works snapshot, keep company-affiliated CS works. 1 core. Array 0-94.
#SBATCH --job-name=x3-ind
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/target/logs/ind-%A_%a.out
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1
source /n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/env.sh
cd /n/fs/resemble/homogenizing-science/worktrees/x3-target-1201/ai-writing/labrel
$CS_ATLAS_ENV_PY -u target_industry.py chunk "$SLURM_ARRAY_TASK_ID"

#!/bin/bash
# absfill.py chunk: stream one chunk (20 parts) of the OpenAlex works snapshot; keep title + abstract of the lab papers with no abstract score. 1 core.
#SBATCH --job-name=e32-absfill
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/entropy32-20261123/logs/absfill-%A_%a.out
set -euo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1
cd "${E32_HERE:-/n/fs/resemble/homogenizing-science/code/ai-writing/entropy32}"
$CS_ATLAS_ENV_PY -u absfill.py chunk "$SLURM_ARRAY_TASK_ID" --id "${E32_BASE:-20261123}"

#!/bin/bash
# X3 CPU analysis: sbatch --export=ALL,CMD="target.py pulls --space abs:specter2_proximity" target_cpu.slurm
#SBATCH --job-name=x3-cpu
#SBATCH --partition=all
#SBATCH --account=allcs
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/target/logs/cpu-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
source /n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/env.sh
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16
cd /n/fs/resemble/homogenizing-science/worktrees/x3-target-1201/ai-writing/labrel
$CS_ATLAS_ENV_PY -u $CMD

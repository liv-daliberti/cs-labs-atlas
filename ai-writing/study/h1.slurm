#!/bin/bash
# H1 step runner: sbatch [opts] h1.slurm <script.py> [args]   (code from this worktree; data paths from paths.sh)
#SBATCH --job-name=h1
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node206
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:59:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201/logs/%x-%A_%a.out
set -euo pipefail
. "${CS_ATLAS_CODE:-/n/fs/resemble/homogenizing-science/code}/paths.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" MPLBACKEND=Agg OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
HERE=/n/fs/resemble/homogenizing-science/worktrees/h1-dlwave-1201/ai-writing
export PYTHONPATH="$HERE/../tools:$HERE/study:$HERE/entropy32:$HERE/embeddings:$HERE/labrel"
export CS_ATLAS_EMBEDDINGS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/h1-dlwave-20261201/emb
cd "$HERE/study"
S=${1:?script}; shift
$CS_ATLAS_ENV_PY -u "$S" "$@"

#!/bin/bash
# X8 student cohorts: sbatch --export=ALL,SNAPSHOT_REPO=<worktree> ai-writing/labrel/students.slurm [build|sa|fit|all]
#SBATCH --job-name=x8-students
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/students/logs/x8-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
export SNAPSHOT_REPO="${SNAPSHOT_REPO:-${SLURM_SUBMIT_DIR:?}}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CS_ATLAS_EMBEDDINGS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb CS_ATLAS_AI_SCHOOLS=all
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 PYTHONDONTWRITEBYTECODE=1
cd "$CS_ATLAS_AI_WRITING/labrel"
STAGES="${*:-build sa fit}"; for st in $STAGES; do $CS_ATLAS_ENV_PY -u students.py $st; done

#!/bin/bash
# X4 seed vs stray. authors: sbatch --array=0-94%12 --cpus-per-task=1 --mem=6G --time=01:00:00 seed.slurm authors   |   run: sbatch --export=ALL,SPACE=<space> seed.slurm run
#SBATCH --job-name=x4-seed
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/seed/logs/%x-%A_%a.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
export SNAPSHOT_REPO="${SNAPSHOT_REPO:-${SLURM_SUBMIT_DIR:?}}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CS_ATLAS_EMBEDDINGS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb CS_ATLAS_AI_SCHOOLS=all   # forced: paths.sh may have exported the old 9-school store
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
cd "$CS_ATLAS_AI_WRITING/labrel"
case "${1:-run}" in
  authors) $CS_ATLAS_ENV_PY -u seed.py authors_chunk "${SLURM_ARRAY_TASK_ID:?}" ;;
  merge) $CS_ATLAS_ENV_PY -u seed.py authors_merge ;;
  *) $CS_ATLAS_ENV_PY -u seed.py "${1:-run}" --space "${SPACE:?}" ;;
esac

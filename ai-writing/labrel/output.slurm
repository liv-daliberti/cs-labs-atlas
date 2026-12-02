#!/bin/bash
# output.py on a compute node from a code snapshot:  sbatch --export=ALL,SNAPSHOT_REPO=<checkout> ai-writing/labrel/output.slurm panel|prod|pairs|sib [--space S]
#SBATCH --job-name=x7-output
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=ai-writing/logs/x7-output-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
export SNAPSHOT_REPO="${SNAPSHOT_REPO:-${SLURM_SUBMIT_DIR:?}}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CS_ATLAS_EMBEDDINGS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb CS_ATLAS_AI_SCHOOLS=all   # unconditional: paths.sh defaults to the old 9-school store
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
cd "$CS_ATLAS_AI_WRITING/labrel"
$CS_ATLAS_ENV_PY -u output.py "$@"

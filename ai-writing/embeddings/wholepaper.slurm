#!/bin/bash
# All-page/all-section SPECTER2 vectors. Each stage checkpoints independently.
#SBATCH --job-name=specter2-whole
#SBATCH --partition=all
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export TRITON_CACHE_DIR="/tmp/specter2-triton-${SLURM_JOB_ID:?}"
export EMB_BUDGET_SCALE=${EMB_BUDGET_SCALE:-2}
cd "$CS_ATLAS_AI_WRITING/embeddings"
set +e
"$CS_ATLAS_ENV_PY" -u wholepaper.py "${1:?stage}" --run "${WHOLE_RUN:?}" --csv-dir "${WHOLE_CSV_DIR:?}" --shard "${WHOLE_SHARD:-${SLURM_ARRAY_TASK_ID:-0}}" --of "${WHOLE_SHARDS:-1}" -j "${SLURM_CPUS_PER_TASK:-4}"
rc=$?
set -e
if [ "$rc" = 75 ]; then
    # A nonzero status keeps downstream afterok jobs waiting; submit a continuation
    # and use the completion-marker controller to launch the next stage.
    if [ "$1" = gpu ]; then resource=(--gres="${WHOLE_GPU_GRES:-gpu:a5000:1}" --account=mltheory); else resource=(); fi
    sbatch --job-name="specter2-whole-$1" --chdir="$CS_ATLAS_CODE" --partition=all "${resource[@]}" --cpus-per-task=4 --mem=24G --time=00:59:00 --exclude=node302,node014,node805,node808 --dependency=afterany:"$SLURM_JOB_ID" --export=ALL,WHOLE_SHARD="${WHOLE_SHARD:-${SLURM_ARRAY_TASK_ID:-0}}" --output="$WHOLE_RUN/logs/$1-%j.out" "$CS_ATLAS_AI_WRITING/embeddings/wholepaper.slurm" "$1"
    exit 0
fi
exit "$rc"

#!/bin/bash
# After the stream array (cn_stream.slurm with CN_PREP_TAG=-labrel40): merge -> per-paper measures -> labrel fits (ladder.py novelty).
#   sbatch --dependency=afterok:<stream array> --export=ALL,SNAPSHOT_REPO=<checkout> ai-writing/citnovelty/cn_labrel40.slurm
#SBATCH --job-name=cn40-post
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=ai-writing/logs/cn40-post-%j.out
set -euo pipefail
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
export SNAPSHOT_REPO="${SNAPSHOT_REPO:-${SLURM_SUBMIT_DIR:?}}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CS_ATLAS_EMBEDDINGS=${CS_ATLAS_EMBEDDINGS:-/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb} CS_ATLAS_AI_SCHOOLS=all
CND=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/citnovelty40
export CN_DATA=$CND CN_UNIVERSE_DB=$CND/universe.sqlite CN_OA_EXTRA=$CND/oa_extra.sqlite CN_PREP_TAG=-labrel40 CN_OF=${CN_OF:-128}
cd "$CS_ATLAS_AI_WRITING/citnovelty"
[ -f "$CND/citnovelty.sqlite" ] || $CS_ATLAS_ENV_PY -u cn_stream.py merge --of "$CN_OF"
[ -f "$CND/results/paper_measures.parquet" ] || $CS_ATLAS_ENV_PY -u cn_measures.py paper
cd ../labrel && $CS_ATLAS_ENV_PY -u ladder.py novelty

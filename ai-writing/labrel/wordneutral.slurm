#!/bin/bash
# X5 summary vectors (SPECTER2 base, Qwen3-Embedding-0.6B) on one GPU: wordneutral.py embed.  sbatch wordneutral.slurm
#SBATCH --job-name=x5-embed
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --exclude=node302,node206
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/labrel/wordneutral/embed-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export CS_ATLAS_EMBEDDINGS=/n/fs/resemble/homogenizing-science/studies/homogenization/work/ai40-20261130/emb CS_ATLAS_AI_SCHOOLS=all
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=true
cd /n/fs/resemble/homogenizing-science/worktrees/x5-wordneutral-1201/ai-writing/labrel
for m in specter2_base qwen3_0p6b; do $CS_ATLAS_ENV_PY -u wordneutral.py embed --model $m || exit 1; done

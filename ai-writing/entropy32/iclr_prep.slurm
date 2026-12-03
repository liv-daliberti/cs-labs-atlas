#!/bin/bash
# X10 prep on one A5000: lab attribution (CPU part) -> abstracts (detector v3 + SPECTER2 proximity) -> paper links -> fetch plan. Idempotent.
#SBATCH --job-name=iclr-prep
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --gres=gpu:a5000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:59:00
#SBATCH --exclude=node302,node014
#SBATCH --output=/n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201/logs/prep-%j.out
set -uo pipefail
. /n/fs/resemble/homogenizing-science/code/paths.sh || exit 1
export SNAPSHOT_REPO=/n/fs/resemble/homogenizing-science/code
export CS_ATLAS_SNAPSHOT_COMMIT=${CS_ATLAS_SNAPSHOT_COMMIT:-$(cat /n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201/CODE_COMMIT)}
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
export LD_LIBRARY_PATH="$CS_ATLAS_ENV_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
export HF_HOME=$CS_ATLAS_HF_HOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false TRITON_CACHE_DIR=/tmp/triton-${SLURM_JOB_ID}
W=/n/fs/resemble/homogenizing-science/studies/homogenization/work/iclr-or-20261201
cd "$CS_ATLAS_AI_WRITING/entropy32"
PYI="$CS_ATLAS_ENV_PY -u iclr_or.py"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
$PYI attribute || exit 1
$PYI abstracts --no-detector || exit 1         # SPECTER2 proximity vectors of every listing abstract (the link stage needs them)
$PYI link || exit 1
if [ -z "${ICLR_PREP_TEST:-}" ]; then
  $PYI plan || exit 1
  [ -n "$(squeue -h -u $USER -n iclr-orfetch -o %i)" ] || sbatch --export=ALL "$CS_ATLAS_SNAPSHOT/ai-writing/entropy32/iclr_orfetch.slurm"   # the fetch chain, same pinned commit
fi
$PYI abstracts --budget 2000; rc=$?             # detector v3 on the abstracts, resumable parts
if [ $rc -eq 75 ]; then sbatch --export=ALL "$CS_ATLAS_SNAPSHOT/ai-writing/entropy32/iclr_prep.slurm"; exit 0; fi
exit $rc

#!/bin/bash
# Stage 13 (tools/pi_photos.py collect): one school per array task, a few schools at a time; a rerun does only the open PIs.
# usage: atlas submit --array=0-<n-1>%8 tools/pi-photos.slurm <school> [<school> ...]
#SBATCH --job-name=pi-photos
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=08:00:00
#SBATCH --output=hierarchy/logs/pi-photos-%A_%a.out
set -u
. "${CS_ATLAS_CODE:-${SLURM_SUBMIT_DIR:?}}/paths.sh" || exit 1
cd "$CS_ATLAS_WORK"
export TMPDIR="${SLURM_TMPDIR:-/tmp/$USER-$SLURM_JOB_ID}"
mkdir -p "$TMPDIR" || exit 1; trap 'rm -rf "$TMPDIR"' EXIT
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh" || exit 1
schools=("$@")
s="${schools[${SLURM_ARRAY_TASK_ID:-0}]:?no school for this task}"
echo "== $s $(date -Is) $(hostname)"
"$CS_ATLAS_PY" -W ignore -u "$CS_ATLAS_TOOLS/pi_photos.py" collect "$s" ${PI_PHOTOS_ARGS:-}

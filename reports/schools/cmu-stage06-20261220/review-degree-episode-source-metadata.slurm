#!/bin/bash
#SBATCH --job-name=cmu-degree-review
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:15:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
. "$SNAPSHOT_REPO/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/schools/cmu-stage06-20261220/review-degree-episode-source-metadata.py" --inventory "$CS_ATLAS_SCRATCH/cmu-stage06-20261220/degree-episode-source-inventory.v1.json" --out "$CS_ATLAS_SCRATCH/cmu-stage06-20261220/degree-independent-machine-facts.v1.json"

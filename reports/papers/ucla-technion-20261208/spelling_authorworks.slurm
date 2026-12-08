#!/bin/bash
#SBATCH --job-name=ucla-spelling-author-works
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --output=/n/fs/resemble/homogenizing-science/scratch/ucla-technion-papers-20261208/spelling-authorworks-%j.log
set -euo pipefail
export TMPDIR=/dev/shm
source /n/fs/resemble/homogenizing-science/code/paths.sh
source "$CS_ATLAS_TOOLS/job_code_snapshot.sh"
TASKROOT="$CS_ATLAS_SCRATCH/ucla-technion-papers-20261208"
export CS_ATLAS_CODE="$TASKROOT/private-ucla"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
unset CS_ATLAS_SCHOOLS_TREE
if [ -r "$HOME/.config/cs-atlas/openalex.env" ]; then set -a; source "$HOME/.config/cs-atlas/openalex.env"; set +a; fi
export OPENALEX_FLOOR=6000
cd "$CS_ATLAS_CODE"
mapfile -t SOURCE_ORCIDS < <("$CS_ATLAS_PY" -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["professional_name_reference"].get("orcid") or []))' "$TASKROOT/ucla-spelling-bibliography-extension.json")
ARGS=()
for SOURCE_ORCID in "${SOURCE_ORCIDS[@]}"; do
  if [ -n "$SOURCE_ORCID" ]; then ARGS+=(--orcid "$SOURCE_ORCID"); fi
done
if [ ${#ARGS[@]} -eq 0 ]; then
  echo 'No ORCID in the retained exact-name DBLP person; no extra identifier queried.'
  exit 0
fi
"$CS_ATLAS_PY" -I -u "$CS_ATLAS_TOOLS/pi_fulltext_affiliation.py" works ucla --snapshot-cutoff 2026-10-14 --source-cache "$TASKROOT/ucla-authorworks-source.sqlite" "${ARGS[@]}" > "$TASKROOT/ucla-spelling-authorworks-api.log" 2>&1

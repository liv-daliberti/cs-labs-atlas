#!/bin/bash
#SBATCH --job-name=ucsb-primary-pages
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${UCSB_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
if [ "${UCSB_SOURCE_MODE:-all}" = unmatched ]; then
    "$CS_ATLAS_PY" -u - <<'PY'
import json
import atlas_paths as P
import periods_school
identities = json.loads(P.data('dblp-ids.json', 'ucsb').read_text())
names = [name for name, record in identities.items() if not record.get('pid')]
print(json.dumps({'source_targets': names}), flush=True)
periods_school.fetch('ucsb', only=names, everyone=True, live_only=True)
PY
else
    "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/periods_school.py" fetch ucsb --all --live-only
fi

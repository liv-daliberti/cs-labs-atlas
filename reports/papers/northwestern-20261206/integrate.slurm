#!/bin/bash
#SBATCH --job-name=nw-paper-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:45:00
set -euo pipefail
: "${NORTHWESTERN_PRIVATE_ROOT:?}"
export CS_ATLAS_CODE="$NORTHWESTERN_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$NORTHWESTERN_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$NORTHWESTERN_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$NORTHWESTERN_PRIVATE_ROOT/listings"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" - <<'CHECK'
import os
from pathlib import Path
import atlas_paths as P
private=Path(os.environ['NORTHWESTERN_PRIVATE_ROOT'])
assert (private/'.overlay.json').exists()
for name in ['pis.json','report.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']:
    path=P.data(name,'northwestern')
    assert path.is_relative_to(private),(name,path)
    print('PRIVATE PATH VERIFIED',name,path,flush=True)
CHECK
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261206/integrate.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" northwestern --force

#!/bin/bash
#SBATCH --job-name=tau-paper-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=00:45:00
set -euo pipefail
: "${TAU_PRIVATE_ROOT:?}"
export CS_ATLAS_CODE="$TAU_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$TAU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TAU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TAU_PRIVATE_ROOT/listings"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" - <<'CHECK'
import os
from pathlib import Path
import atlas_paths as P
private=Path(os.environ['TAU_PRIVATE_ROOT'])
assert (private/'.overlay.json').exists()
for name in ['pis.json','report.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']:
    path=P.data(name,'tau')
    assert path.is_relative_to(private),(name,path)
    print('PRIVATE PATH VERIFIED',name,path,flush=True)
CHECK
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/merge_all_years.py"
"$CS_ATLAS_PY" - <<'COPY'
import os,shutil
from pathlib import Path
import atlas_paths as P
for name in ['post-snapshot-works.json','census-overrides-school.json']:
    src=P.reviewed_path(name,'tau',code=Path(os.environ['TAU_REPORT']).parents[2])
    if src.exists():
        private=Path(os.environ['TAU_PRIVATE_ROOT'])
        dst=P.data(name,'tau')
        assert dst.is_relative_to(private) and dst.parent.resolve().is_relative_to(private)
        if dst.is_symlink():dst.unlink()
        shutil.copy2(src,P.data_w(name,'tau'))
COPY
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/integrate.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" tau --force

"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/verify_trial.py"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/archive_primary_sources.py"

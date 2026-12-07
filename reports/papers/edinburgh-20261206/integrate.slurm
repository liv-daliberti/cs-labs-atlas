#!/bin/bash
#SBATCH --job-name=edinburgh-paper-integration
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=01:00:00
set -euo pipefail
: "${EDINBURGH_PRIVATE_ROOT:?}"
export CS_ATLAS_CODE="$EDINBURGH_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$EDINBURGH_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$EDINBURGH_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$EDINBURGH_PRIVATE_ROOT/listings"
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/review_aliases.py"
"$CS_ATLAS_PY" - <<'CHECK'
import os
from pathlib import Path
import atlas_paths as P
private=Path(os.environ['EDINBURGH_PRIVATE_ROOT'])
assert (private/'.overlay.json').exists()
for name in ['pis.json','report.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']:
    path=P.data(name,'edinburgh')
    assert path.is_relative_to(private),(name,path)
    print('PRIVATE PATH VERIFIED',name,path,flush=True)
CHECK
if [ -f "$EDINBURGH_REPORT/orcid-supplement/all-years-api-proposals.json.gz" ]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/merge_window_queries.py"
fi
if [ -f "$EDINBURGH_REPORT/all-years-api-proposals.json.gz" ]; then
  "$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/merge_all_years.py"
fi
"$CS_ATLAS_PY" - <<'COPY'
import os,shutil
from pathlib import Path
import atlas_paths as P
private=Path(os.environ['EDINBURGH_PRIVATE_ROOT']);code=Path(os.environ['EDINBURGH_REPORT']).parents[2]
for name in ['identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json']:
    src=P.reviewed_path(name,'edinburgh',code=code)
    dst=P.data(name,'edinburgh')
    assert dst.is_relative_to(private) and dst.parent.resolve().is_relative_to(private)
    if dst.is_symlink():dst.unlink()
    if src.exists():shutil.copy2(src,P.data_w(name,'edinburgh'))
COPY
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/integrate.py"
if [ "${EDINBURGH_PREPARE_ONLY:-0}" = 1 ]; then exit 0; fi
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" edinburgh --force

"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/edinburgh-20261206/verify_trial.py"

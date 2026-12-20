#!/bin/bash
#SBATCH --job-name=epfl-thesis-events
#SBATCH --partition=all
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --exclude=node302,node014,node805,node808
set -euo pipefail
: "${EPFL_CANDIDATE_ROOT:?private candidate root required}"
: "${EPFL_VERIFY_RUN:?private run directory required}"
: "${SNAPSHOT_REPO:?committed worktree required}"
export CS_ATLAS_CODE="$EPFL_CANDIDATE_ROOT"
export CS_ATLAS_WORK="$EPFL_CANDIDATE_ROOT"
export CS_ATLAS_HIERARCHY="$EPFL_CANDIDATE_ROOT/hierarchy"
export CS_ATLAS_CENSUS="$EPFL_CANDIDATE_ROOT/census"
export CS_ATLAS_PERIODS="$EPFL_CANDIDATE_ROOT/periods"
export CS_ATLAS_LISTINGS="$EPFL_CANDIDATE_ROOT/listings"
export CS_ATLAS_CAPTURES="$EPFL_CANDIDATE_ROOT/captures"
export CS_ATLAS_SCHOOLS_TREE="$EPFL_CANDIDATE_ROOT/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$CS_ATLAS_CODE/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
mkdir -p "$EPFL_VERIFY_RUN"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" - <<'PYGUARD'
import json
from pathlib import Path
import atlas_paths as P
root=Path(P.CODE).resolve()
outputs={name:P.data(name,'epfl') for name in ('pis.json','students.json','report.json','collection.json.gz')}
outputs['shared_student_audit']=P.data('student-audit.json')
for name,path in outputs.items():
    assert path.resolve().is_relative_to(root),(name,str(path),str(path.resolve()))
assert outputs['collection.json.gz'].is_file(),'Original collection input missing'
print(json.dumps(dict(private_data_root=str(root),verified_paths={k:str(v) for k,v in outputs.items()})))
PYGUARD
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u reports/schools/epfl-stage06-20261219/doctoral-thesis-event-facts.py

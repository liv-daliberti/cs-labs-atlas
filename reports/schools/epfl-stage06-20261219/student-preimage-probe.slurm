#!/bin/bash
#SBATCH --job-name=epfl-student-probe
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
# Read-only probe: stop before corrections and all native output writes.
: "${EPFL_PROBE_OUT:?private output required}"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u - <<'PYPROBE'
import json,hashlib,os
from pathlib import Path
import atlas_paths as P
from pihier.common import Ctx
from pihier import census,students
out=Path(os.environ['EPFL_PROBE_OUT']);assert out.resolve().is_relative_to(P.SCRATCH.resolve()) and not out.exists(), 'Preserve prior probes'
ctx=Ctx('epfl',out=P.data('pis.json','epfl').parent)
census.load(ctx);census.reviewed_inputs(ctx);census.pi_records(ctx);census.index_pis(ctx)
class Captured(Exception):pass
def capture_preimage(context,stu):
 rows=[]
 for pi,group in sorted(stu.items()):
  for student,member in sorted(group.items()):
   sha=hashlib.sha256(json.dumps(member,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
   rows.append(dict(pi=pi,student=student,expected_member_sha256=sha,pre_correction_member=member))
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(dict(school='epfl',members=rows,code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT']),indent=2,ensure_ascii=False)+'\n')
 print(json.dumps(dict(captured_members=len(rows),output=str(out))))
 raise Captured
students.corrections=capture_preimage
try:students.gather(ctx)
except Captured:pass
else:raise RuntimeError('Pre-correction probe was never reached')
PYPROBE

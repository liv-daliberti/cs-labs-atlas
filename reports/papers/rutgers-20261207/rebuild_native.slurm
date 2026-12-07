#!/bin/bash
#SBATCH --job-name=rutgers-native-rebuild
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
export CS_ATLAS_CODE="${RUTGERS_CANONICAL_CODE:?}"
unset CS_ATLAS_HIERARCHY CS_ATLAS_SCHOOLS_TREE CS_ATLAS_LISTINGS
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" - <<'PY'
import os,shutil,json,subprocess
from pathlib import Path
import atlas_paths as P
report=Path(os.environ['RUTGERS_REPORT'])
expected=json.loads((report/'receipt.json').read_text())['inputs']['pis.json']['path']
assert str(P.data('pis.json','rutgers'))==expected,'Canonical route must match the pinned original package'
out=report/'native-before-integration'
out.mkdir(parents=True,exist_ok=True)
for name in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']:
    dst=out/name
    if not dst.exists():shutil.copy2(P.data(name,'rutgers'),dst)
private=Path(os.environ['RUTGERS_PRIVATE_ROOT'])
names=['dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']
query='import json,atlas_paths as P; print(json.dumps({n:str(P.data(n,"rutgers")) for n in '+repr(names)+'}))'
env=dict(os.environ,CS_ATLAS_CODE=str(private),CS_ATLAS_HIERARCHY=str(private/'hierarchy'),
         CS_ATLAS_SCHOOLS_TREE=str(private/'school-data'),CS_ATLAS_LISTINGS=str(private/'listings'))
paths=json.loads(subprocess.check_output([str(P.PY),'-c',query],env=env,text=True))
for name in names:
    src=Path(paths[name])
    assert src.is_relative_to(private) and src.is_file(),src
    shutil.copy2(src,P.data_w(name,'rutgers'))
PY
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" rutgers --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" rutgers --json "$RUTGERS_REPORT/native-validation.json"
"$CS_ATLAS_SNAPSHOT/bin/atlas" paper-code status rutgers --write
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/rutgers-20261207/finish_integration.py"

"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/rutgers-20261207/update_report.py"

#!/bin/bash
#SBATCH --job-name=nw-native-rebuild
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:45:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" - <<'PY'
import os,shutil
from pathlib import Path
import atlas_paths as P
out=Path(os.environ['NORTHWESTERN_REPORT'])/'native-before-integration'
out.mkdir(parents=True,exist_ok=True)
for name in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']:
    dst=out/name
    if not dst.exists():shutil.copy2(P.data(name,'northwestern'),dst)
private=Path(os.environ['NORTHWESTERN_PRIVATE_ROOT'])
for name in ['dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']:
    src=P.data(name,'northwestern',root=private/'hierarchy')
    assert src.is_relative_to(private),src
    shutil.copy2(src,P.data_w(name,'northwestern'))
PY
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/pi_hierarchy.py" northwestern --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/validate.py" northwestern --json "$NORTHWESTERN_REPORT/native-validation.json"
"$CS_ATLAS_SNAPSHOT/bin/atlas" paper-code status northwestern --write
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261206/finish_integration.py"

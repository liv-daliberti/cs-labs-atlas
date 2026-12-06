#!/bin/bash
#SBATCH --job-name=tau-check-exports
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=00:15:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
"$CS_ATLAS_PY" - <<'PY'
import hashlib,json,os,shutil
from pathlib import Path
report=Path(os.environ['TAU_REPORT']);baseline=json.loads((report/'baseline-files.json').read_text())
backup=report/'native-before-integration';backup.mkdir(exist_ok=True)
for name in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']:
    source=Path(baseline[name]['path']);assert hashlib.sha256(source.read_bytes()).hexdigest()==baseline[name]['sha256']
    target=backup/name
    if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==baseline[name]['sha256']
    else:shutil.copy2(source,target)
target=Path(os.environ['TAU_PRIVATE_ROOT'])/'trial-table';target.mkdir(exist_ok=True)
for source in (report.parents[1]/'schools'/'easy-wins-20261126').iterdir():
    if source.is_file():shutil.copy2(source,target/source.name)
PY
export CS_ATLAS_CODE="$TAU_PRIVATE_ROOT"
export CS_ATLAS_HIERARCHY="$TAU_PRIVATE_ROOT/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$TAU_PRIVATE_ROOT/school-data"
export CS_ATLAS_LISTINGS="$TAU_PRIVATE_ROOT/listings"
export TAU_TABLE_DIR="$TAU_PRIVATE_ROOT/trial-table"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/tau-20261206/finish_integration.py"

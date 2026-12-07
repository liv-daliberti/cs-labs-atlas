#!/bin/bash
#SBATCH --job-name=usc-paper-source-inventory
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=12G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
export SNAPSHOT_DIR="$CS_ATLAS_SCRATCH/usc-paper-snapshots/${SLURM_JOB_ID:?}"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
trap snapshot_remove EXIT
export PYTHONPATH="$CS_ATLAS_TOOLS"
recipe="$CS_ATLAS_SNAPSHOT/reports/papers/usc-20261207"
"$CS_ATLAS_PY" - <<'BASELINE'
import atlas_paths as P,os,json,hashlib,shutil
from pathlib import Path
out=Path(os.environ['USC_REPORT']);before=out/'native-before';before.mkdir(exist_ok=True)
entries={}
for n in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz']:
 p=P.data(n,'usc');target=before/n
 if not target.exists():shutil.copy2(p,target)
 sha=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==sha
 entries[n]=dict(path=str(p),sha256=sha)
(out/'baseline-files.json').write_text(json.dumps(entries,indent=2)+'\n')
BASELINE
"$CS_ATLAS_PY" -u "$recipe/collect.py" ${USC_REUSE_DBLP:+--reuse-dblp}

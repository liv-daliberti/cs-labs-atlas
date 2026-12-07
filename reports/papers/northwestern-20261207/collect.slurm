#!/bin/bash
#SBATCH --job-name=northwestern-papers
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:45:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
: "${NW_REPORT:?}"
mkdir -p "$NW_REPORT"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261207/collect.py" "$NW_REPORT/collect.py"
cp "$CS_ATLAS_SNAPSHOT/reports/papers/northwestern-20261207/name-aliases.json" "$NW_REPORT/name-aliases.json"
"$CS_ATLAS_PY" - <<'BASELINE'
import hashlib,json,os
from pathlib import Path
import atlas_paths as P
out=Path(os.environ['NW_REPORT']);target=out/'baseline-files.json'
entries={n:dict(path=str(P.data(n,'northwestern')),sha256=hashlib.sha256(P.data(n,'northwestern').read_bytes()).hexdigest()) for n in ['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','census-overrides-school.json']}
if target.exists():assert json.loads(target.read_text())==entries,'Canonical Northwestern baseline changed during source collection'
else:target.write_text(json.dumps(entries,indent=2)+'\n')
BASELINE
"$CS_ATLAS_PY" -u "$NW_REPORT/collect.py" ${NW_REUSE_DBLP:+--reuse-dblp}

#!/bin/bash
#SBATCH --job-name=ucsb-shumo-final
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=00:59:00
set -euo pipefail
. "${CS_ATLAS_CODE:?}/paths.sh"
. "$CS_ATLAS_CODE/tools/job_code_snapshot.sh"
export PYTHONPATH="$CS_ATLAS_TOOLS"
export CS_ATLAS_CODE="${UCSB_PRIVATE_ROOT:?}"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
ucsb_tmp=$("$CS_ATLAS_PY" -c "import atlas_paths as P; print(P.school_part('ucsb', 'tmp'))")
export TMPDIR="$ucsb_tmp/job-${SLURM_JOB_ID:?}"
mkdir -p "$TMPDIR"
export SQLITE_TMPDIR="$TMPDIR"
"$CS_ATLAS_PY" - <<'PYDATA'
import os,shutil,sqlite3
import atlas_paths as P
from pathlib import Path
src=P.data('census-overrides-school.json','ucsb',root=os.environ['CS_ATLAS_SNAPSHOT'],layout='split')
shutil.copy2(src,P.data_w('census-overrides-school.json','ucsb'))
source=sqlite3.connect(Path(os.environ['UCSB_RUN_DIR'])/'followup-sources.sqlite')
target=sqlite3.connect(P.data_w('school-captures.sqlite','ucsb'))
for table,col in [('live','url'),('captures','capture_url')]:
 for url,sha in target.execute(f'select {col},sha256 from {table}'):
  row=source.execute(f'select sha256 from {table} where {col}=?',(url,)).fetchone()
  assert row and row[0]==sha,('concurrent capture change',url)
source.backup(target);target.close();source.close()
PYDATA
run() { "$CS_ATLAS_PY" -u "$CS_ATLAS_TOOLS/$@"; }
run census_build.py ucsb
run pi_hierarchy.py ucsb --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucsb-20261216/all_author_profiles.py"
unset OPENALEX_API_KEY
run dblp_recover.py ucsb --workers 4
run pi_hierarchy.py ucsb --force
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucsb-20261216/all_author_profiles.py"
run paper_code.py status ucsb --write > "$UCSB_RUN_DIR/code-status.json"
run lab_paper_copies.py ucsb
run validate.py ucsb --json "$UCSB_RUN_DIR/validation.json"
"$CS_ATLAS_PY" -u "$CS_ATLAS_SNAPSHOT/reports/papers/ucsb-20261216/coverage_report.py"

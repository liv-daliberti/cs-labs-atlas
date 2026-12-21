#!/bin/bash
#SBATCH --job-name=cmu-one-roster
#SBATCH --partition=all
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --exclude=node302,node014,node805,node807,node808
set -euo pipefail
: "${SNAPSHOT_REPO:?}"
: "${CMU_CANDIDATE_ROOT:?}"
: "${CMU_ROSTER_URL:?}"
export CS_ATLAS_CODE="$CMU_CANDIDATE_ROOT"
export CS_ATLAS_WORK="$CS_ATLAS_CODE"
export CS_ATLAS_HIERARCHY="$CS_ATLAS_CODE/hierarchy"
export CS_ATLAS_CENSUS="$CS_ATLAS_CODE/census"
export CS_ATLAS_PERIODS="$CS_ATLAS_CODE/periods"
export CS_ATLAS_LISTINGS="$CS_ATLAS_CODE/listings"
export CS_ATLAS_CAPTURES="$CS_ATLAS_CODE/captures"
export CS_ATLAS_SCHOOLS_TREE="$CS_ATLAS_CODE/school-data"
export CS_ATLAS_DATA_LAYOUT=school
. "$CS_ATLAS_CODE/paths.sh"
. "$SNAPSHOT_REPO/tools/job_code_snapshot.sh"
cd "$CS_ATLAS_SNAPSHOT"
PYTHONPATH="$CS_ATLAS_TOOLS" "$CS_ATLAS_PY" -u - <<'PY'
import json
import os
import student_recall as R
urls = [os.environ['CMU_ROSTER_URL']]
if os.environ.get('CMU_CAPTURE_MLD_JSON') == '1':
    urls.extend(['https://ml.cmu.edu/peopleindexes/phd-students-index.v1.json',
                 'https://ml.cmu.edu/peopleindexes/alumni-phd-index.v1.json'])
for url in urls:
    print(json.dumps(dict(attempting_exact_source=url)), flush=True)
    try:
        result = R.capture('cmu', 'Louis-Philippe Morency', url)
    except (SystemExit, RuntimeError, OSError) as error:
        print(json.dumps(dict(url=url, capture_error=str(error))), flush=True)
    else:
        print(json.dumps(result), flush=True)
PY

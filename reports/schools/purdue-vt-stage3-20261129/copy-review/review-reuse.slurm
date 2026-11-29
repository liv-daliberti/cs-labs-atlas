#!/bin/bash
# Read-only catalog review: source matching and physical copy checks, no import.
#SBATCH --job-name=purdue-vt-reuse-review
#SBATCH --partition=all
#SBATCH --account=mltheory
#SBATCH --exclude=node302,node014,node805,node808
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:59:00
#SBATCH --signal=B:USR1@900
#SBATCH --output=fulltext-push/logs/purdue-vt-reuse-review-%j.out
set -u
. "${CS_ATLAS_CODE:-$SLURM_SUBMIT_DIR}/paths.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/job_snapshot.sh" || exit 1
. "$CS_ATLAS_CODE/fulltext-push/loop_job.sh" || exit 1
export LR_SCHOOLS="purdue vt" LR_SOURCE_SCHOOLS=all LR_SOURCES_MATCH_ONLY=1
export CS_ATLAS_FT_LOCAL_REUSE="${LR_DATA:?set private LR_DATA directory}"
export COPY_QUALITY_CACHE_DIR="$CS_ATLAS_FT_LOCAL_REUSE/quality-cache"
mkdir -p "$COPY_QUALITY_CACHE_DIR" || exit 1
cd "$CS_ATLAS_FULLTEXT_PUSH/local-reuse" || exit 1
RESTART_LOG="$CS_ATLAS_FT_LOCAL_REUSE/restarts.jsonl"
export REUSE_REVIEW_SCRIPT="${REUSE_REVIEW_SCRIPT:-$SLURM_SUBMIT_DIR/reports/schools/purdue-vt-stage3-20261129/copy-review/review-reuse.slurm}"
review_pass() {
    trap 'kill -TERM "$child" 2>/dev/null; wait "$child"; exit 143' TERM INT
    exec 7>"$CS_ATLAS_FT_LOCAL_REUSE/.run.lock"
    flock -n 7 || exit 0
    "$CS_ATLAS_COLLECTOR_PY" -I -u lr_common.py snapshot &
    child=$!
    wait "$child" || exit $?
    "$CS_ATLAS_COLLECTOR_PY" -I -u reuse_import.py plan &
    child=$!
    wait "$child" || exit $?
    "$CS_ATLAS_COLLECTOR_PY" -I -u - <<'PY' &
import datetime
import json
import os
import runpy
import sqlite3
from collections import Counter
from pathlib import Path

module = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse' / 'reuse_import.py'))
out = Path(os.environ['CS_ATLAS_FT_LOCAL_REUSE'])

def save_review(school, accepted, stamp, dry):
    assert dry is True
    doc = dict(school=school, reviewed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               dry=True, imports_performed=0, accepted=accepted)
    (out / f'accepted-{school}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    return len(accepted)

# The existing importer performs its unchanged physical PDF, SHA, title/DOI and
# quality checks. Its catalog-writing callback is replaced by a report writer;
# dry=True independently prevents object placement or proposal status changes.
module['do_import'].__globals__['write_school'] = save_review
module['do_import'](dry=True)

# A second read-only pass asks the same current physical validator about each
# already-present asset whose catalog identity kept it out of the copy count.
paths = module['F'].P
for school in ('purdue', 'vt'):
    measured = json.loads(paths.data('copies.json', school).read_text())
    held = [(key, r) for key, r in measured['papers'].items() if r.get('status') == 'identity_unconfirmed']
    con = sqlite3.connect((paths.store(school) / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    reviewed = []
    for key, paper in held:
        wid = paper.get('catalog')
        work = con.execute('select * from works where id=?', (wid,)).fetchone()
        if not work:
            reviewed.append(dict(key=key, work_id=wid, outcome='catalog_work_missing'))
            continue
        work = dict(work)
        candidates = [dict(a) for a in con.execute("select * from assets where work_id=? and kind='pdf'", (wid,))]
        if work.get('file_path') and work.get('sha256'):
            candidates.append(dict(path=work['file_path'], sha256=work['sha256'], identity_check=work.get('identity_check')))
        seen, results = set(), []
        for asset in candidates:
            sig = (asset.get('path'), asset.get('sha256'))
            if sig in seen or not all(sig):
                continue
            seen.add(sig)
            src = paths.store(school) / asset['path']
            result = dict(source_path=str(src), sha256=asset['sha256'], old_identity=asset.get('identity_check'))
            try:
                pages, ident, size = module['check'](school, work, src, asset['sha256'])
                result.update(outcome='positive_physical_identity', identity=ident, pages=pages, bytes=size)
            except Exception as exc:
                result.update(outcome='held', reason=str(exc))
            results.append(result)
        reviewed.append(dict(key=key, work_id=wid, title=work['title'], doi=work.get('doi'),
                             catalog_status=work['status'], results=results,
                             outcome='positive_physical_identity' if any(r['outcome'] == 'positive_physical_identity' for r in results)
                             else 'held' if results else 'no_pdf_asset'))
    con.close()
    summary = dict(Counter(r['outcome'] for r in reviewed))
    (out / f'own-identity-{school}.json').write_text(json.dumps(dict(school=school, imports_performed=0, summary=summary, rows=reviewed), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(school=school, own_identity_review=summary)), flush=True)
PY
    child=$!
    wait "$child"
}
export -f review_pass
run_restartable "$REUSE_REVIEW_SCRIPT" -- bash -c review_pass

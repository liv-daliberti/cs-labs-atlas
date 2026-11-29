"""Count final native copies and the frozen original inventory using production rules."""
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3

reuse = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse/reuse_import.py'))
F, P = reuse['F'], reuse['F'].P
import lab_paper_copies as LC

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
os.environ['COPY_QUALITY_CACHE_DIR'] = str(base / 'copy-apply-quality')
assert P.overlay_main() is not None
native_path = P.data('lab_papers.jsonl.gz', 'cambridge')
native_sha = hashlib.sha256(native_path.read_bytes()).hexdigest()
expected = json.loads((base / 'candidate-04-native-readiness.json').read_text())
assert native_sha == expected['native']['lab_papers.jsonl.gz']['sha256']
output = base / 'final-native-copy-counts.json'
assert not output.exists()
shutil.copyfile(P.data('copies.json', 'cambridge'), base / 'copies-before-final-recount.json')
LC.run('cambridge')
current = json.loads(P.data('copies.json', 'cambridge').read_text())
assert current['summary']['lab_papers'] == 4810
spec = json.loads((base / 'copy-prep/baseline-paths.json').read_text())
original = Path(spec['native_path']).read_bytes()
assert hashlib.sha256(original).hexdigest() == spec['native_sha256']
rows = [json.loads(line) for line in gzip.decompress(original).splitlines()]
status, by_doi = {}, {}
with sqlite3.connect((P.store('cambridge') / 'catalog.sqlite').resolve().as_uri() + '?mode=ro', uri=True, timeout=120) as db:
    aliases = dict(db.execute('select alias_id,canonical_id from work_alias'))
    for wid, doi, state, identity in LC.chunks(db, 'id,doi,status,identity_check'):
        wid = aliases.get(wid, wid)
        if state == 'downloaded' and identity == LC.PENDING:
            state = 'identity_unconfirmed'
        if status.get(wid) not in LC.LOCAL:
            status[wid] = state
        if doi and (state in LC.LOCAL or LC.ndoi(doi) not in by_doi):
            by_doi[LC.ndoi(doi)] = wid
    for alias, canonical in aliases.items():
        status.setdefault(alias, status.get(canonical))
    papers, counts = LC.resolve('cambridge', rows, status, by_doi, set(), alias=aliases,
        quality=lambda wid, state: LC.CQ.catalog_status(db, P.store('cambridge'), wid, state))
assert len(papers) == 4632
fixed = dict(summary=dict(school='cambridge', lab_papers=len(papers), **counts,
    local_share=counts['local'] / len(papers)), papers=papers,
    note='Frozen original inventory measurement isolates copy recovery; the current scientific inventory separately excludes reviewed nonresearch/dated records.')
(base / 'final-fixed-original-copy-counts.json').write_text(json.dumps(fixed, ensure_ascii=False) + '\n')
assert hashlib.sha256(native_path.read_bytes()).hexdigest() == native_sha
output.write_text(json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    current=current['summary'], fixed_original=fixed['summary'], native_sha256=native_sha,
    quality_cache=str(base / 'copy-apply-quality'), method='Unchanged production lab_paper_copies.run and resolve with actual-asset quality/identity checks; no title-only local match.'), indent=2) + '\n')
print(output)

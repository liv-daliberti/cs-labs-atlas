"""Check retention of initial CUHK Shenzhen associations after the reviewed identity pass."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import atlas_paths as P

run=Path(os.environ['CUHKSZ_RUN_DIR'])
old=run/os.environ.get('CUHKSZ_RETENTION_BASELINE','initial-collection')
for row in json.loads((old/'snapshot.json').read_text())['files']:
    assert hashlib.sha256((old/row['file']).read_bytes()).hexdigest()==row['sha256']
def read(path):
    with gzip.open(path,'rt') as stream:return [json.loads(line) for line in stream]
def key(row):return row.get('work') or row.get('oa')
before=read(old/'lab_papers.jsonl.gz')
after=read(P.data('lab_papers.jsonl.gz','cuhksz'))
current={(p['pi'],key(p)):p for p in after}
assert len(current)==len(after)
exact=[];replaced=[];missing=[]
for p in before:
    if (p['pi'],key(p)) in current:
        exact.append((p['pi'],key(p)));continue
    candidates=[q for q in after if q['pi']==p['pi'] and (key(p) in {key(e) for e in q.get('editions') or []} or (p.get('doi') and p['doi']==q.get('doi')))]
    if len(candidates)==1:
        replaced.append(dict(professor=p['pi'],before=key(p),after=key(candidates[0]),basis='exact source-edition ID or accepted DOI'))
    else:missing.append(dict(professor=p['pi'],work=key(p),title=p.get('title'),candidate_matches=len(candidates)))
result=dict(school='cuhksz',baseline=old.name,initial_associations=len(before),final_associations=len(after),retained_exact=len(exact),exact_edition_replacements=replaced,unexplained_losses=missing,universal_publication_completeness_claim=False)
(run/os.environ.get('CUHKSZ_RETENTION_REPORT','native-retention.json')).write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
print(json.dumps({k:result[k] for k in ['initial_associations','final_associations','retained_exact']}|dict(exact_edition_replacements=len(replaced),unexplained_losses=len(missing))))
assert not missing,'Review every unexplained association loss before publication'

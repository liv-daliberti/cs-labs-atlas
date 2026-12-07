"""Union complete-window query channels while retaining every original response."""
import collections
import gzip
import json
import os
import shutil
from pathlib import Path

OUT=Path(os.environ['RUTGERS_REPORT'])


def read(path):
    return json.load(gzip.open(path,'rt'))


def main():
    base=OUT/'author-id-window-api-proposals.json.gz'
    source=OUT/'author-id-window-api-source-works.jsonl.gz'
    if not base.exists():shutil.copy2(OUT/'all-years-api-proposals.json.gz',base)
    if not source.exists():shutil.copy2(OUT/'all-years-api-source-works.jsonl.gz',source)
    docs=[('author_ids_or_orcid_fallback',read(base),source)]
    for path in sorted(OUT.glob('*-supplement/all-years-api-proposals.json.gz')):
        docs.append((path.parent.name,read(path),path.with_name('all-years-api-source-works.jsonl.gz')))
    expected={r['pi'] for r in docs[0][1]['receipts']}
    assert expected and all(len(doc['receipts'])==len(expected) and {r['pi'] for r in doc['receipts']}==expected for name,doc,src in docs)
    assert not any(r['status']=='api_partial' for name,doc,src in docs for r in doc['receipts']), 'Partial query coverage requires retry'
    proposals={}
    for name,doc,src in docs:
        for p in doc['proposals']:proposals.setdefault((p['pi'],p['work']),p)
    queries={name:{r['pi']:r for r in doc['receipts']} for name,doc,src in docs}
    by_pi=collections.Counter(p['pi'] for p in proposals.values())
    receipts=[dict(pi=pi,status='checked' if any(rows[pi]['status']=='checked' for rows in queries.values()) else 'no_reviewed_author_or_orcid_target',
                   channels={name:rows[pi] for name,rows in queries.items()},novel_associations=by_pi[pi]) for pi in sorted(expected)]
    union=dict(calls=sum(doc['calls'] for name,doc,src in docs),credits=sum(doc['credits'] for name,doc,src in docs),
               remaining=docs[-1][1]['remaining'],receipts=receipts,proposals=list(proposals.values()),query_channels=[name for name,doc,src in docs])
    with gzip.open(OUT/'all-years-api-proposals.json.gz','wt') as f:json.dump(union,f,ensure_ascii=False)
    (OUT/'all-years-api-proposals.json').write_text(json.dumps(union,indent=1,ensure_ascii=False)+'\n')
    with (OUT/'all-years-api-source-works.jsonl.gz').open('wb') as f:
        for name,doc,src in docs:
            with src.open('rb') as original:shutil.copyfileobj(original,f)
    print('Complete-window union',len(receipts),'PIs',union['calls'],'calls',len(proposals),'novel associations')


if __name__=='__main__':main()

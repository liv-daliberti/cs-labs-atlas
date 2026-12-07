"""Union author-ID and trusted-ORCID window queries without double counting."""
import collections,gzip,json,os,shutil
from pathlib import Path
OUT=Path(os.environ['EDINBURGH_REPORT'])
def read(p):return json.load(gzip.open(p,'rt'))
def main():
    base=OUT/'author-id-window-api-proposals.json.gz';source=OUT/'author-id-window-api-source-works.jsonl.gz'
    if not base.exists():shutil.copy2(OUT/'all-years-api-proposals.json.gz',base)
    if not source.exists():shutil.copy2(OUT/'all-years-api-source-works.jsonl.gz',source)
    a=read(base);b=read(OUT/'orcid-supplement/all-years-api-proposals.json.gz')
    assert len(a['receipts'])==len(b['receipts'])==190
    assert not any(r['status']=='api_partial' for d in [a,b] for r in d['receipts']), 'Partial API coverage requires retry before integration'
    proposals={}
    for d in [a,b]:
        for p in d['proposals']:proposals.setdefault((p['pi'],p['work']),p)
    by_pi=collections.Counter(p['pi'] for p in proposals.values());supp={r['pi']:r for r in b['receipts']};receipts=[]
    for r in a['receipts']:
        s=supp[r['pi']];receipts.append(dict(pi=r['pi'],status='checked' if 'checked' in [r['status'],s['status']] else r['status'],
            author_id_or_fallback_query=r,trusted_orcid_query=s,novel_associations=by_pi[r['pi']]))
    union=dict(calls=a['calls']+b['calls'],credits=a['credits']+b['credits'],remaining=b['remaining'],receipts=receipts,proposals=list(proposals.values()),
        query_channels=['reviewed_author_id_or_orcid_fallback','trusted_orcid_supplement'],supplement_novel_associations=len(proposals)-len({(p['pi'],p['work']) for p in a['proposals']}))
    with gzip.open(OUT/'all-years-api-proposals.json.gz','wt') as f:json.dump(union,f,ensure_ascii=False)
    (OUT/'all-years-api-proposals.json').write_text(json.dumps(union,indent=1,ensure_ascii=False)+'\n')
    with (OUT/'all-years-api-source-works.jsonl.gz').open('wb') as f:
        for p in [source,OUT/'orcid-supplement/all-years-api-source-works.jsonl.gz']:
            with p.open('rb') as src:shutil.copyfileobj(src,f)
    print('Complete-window union',len(receipts),'PIs',union['calls'],'calls',len(proposals),'novel associations; supplement',union['supplement_novel_associations'])
if __name__=='__main__':main()

"""Union author-ID and trusted-ORCID window queries without double counting."""
import collections,gzip,json,os,shutil
from pathlib import Path
OUT=Path(os.environ['STONYBROOK_REPORT'])
def read(p):return json.load(gzip.open(p,'rt'))
def main():
    base=OUT/'author-id-window-api-proposals.json.gz';source=OUT/'author-id-window-api-source-works.jsonl.gz'
    if not base.exists():shutil.copy2(OUT/'all-years-api-proposals.json.gz',base)
    if not source.exists():shutil.copy2(OUT/'all-years-api-source-works.jsonl.gz',source)
    a=read(base);b=read(OUT/'orcid-supplement/all-years-api-proposals.json.gz')
    c=read(OUT/'missing-ids-supplement/all-years-api-proposals.json.gz') if (OUT/'missing-ids-supplement/all-years-api-proposals.json.gz').exists() else None
    d=read(OUT/'new-orcids-supplement/all-years-api-proposals.json.gz') if (OUT/'new-orcids-supplement/all-years-api-proposals.json.gz').exists() else None
    e=read(OUT/'new-identities-supplement/all-years-api-proposals.json.gz') if (OUT/'new-identities-supplement/all-years-api-proposals.json.gz').exists() else None
    peng_doc=read(OUT/'peng-scope-supplement/all-years-api-proposals.json.gz') if (OUT/'peng-scope-supplement/all-years-api-proposals.json.gz').exists() else None
    docs=[a,b]+([c] if c else [])+([d] if d else [])+([e] if e else [])+([peng_doc] if peng_doc else [])
    expected={r['pi'] for r in a['receipts']}
    assert expected and all({r['pi'] for r in d['receipts']}==expected and len(d['receipts'])==len(expected) for d in docs)
    assert not any(r['status']=='api_partial' for d in docs for r in d['receipts']), 'Partial API coverage requires retry before integration'
    proposals={}
    for doc in docs:
        for p in doc['proposals']:proposals.setdefault((p['pi'],p['work']),p)
    by_pi=collections.Counter(p['pi'] for p in proposals.values());supp={r['pi']:r for r in b['receipts']};extra={r['pi']:r for r in c['receipts']} if c else {};receipts=[]
    new_orcids={r['pi']:r for r in d['receipts']} if d else {}
    new_ids={r['pi']:r for r in e['receipts']} if e else {}
    peng_queries={r['pi']:r for r in peng_doc['receipts']} if peng_doc else {}
    for r in a['receipts']:
        s=supp[r['pi']];receipts.append(dict(pi=r['pi'],status='checked' if 'checked' in [r['status'],s['status'],extra.get(r['pi'],{}).get('status'),new_orcids.get(r['pi'],{}).get('status'),new_ids.get(r['pi'],{}).get('status'),peng_queries.get(r['pi'],{}).get('status')] else r['status'],
            author_id_or_fallback_query=r,trusted_orcid_query=s,low_volume_query=extra.get(r['pi']),new_orcid_query=new_orcids.get(r['pi']),new_identity_query=new_ids.get(r['pi']),scoped_identity_query=peng_queries.get(r['pi']),novel_associations=by_pi[r['pi']]))
    union=dict(calls=sum(d['calls'] for d in docs),credits=sum(d['credits'] for d in docs),remaining=docs[-1]['remaining'],receipts=receipts,proposals=list(proposals.values()),
        query_channels=['reviewed_author_id_or_orcid_fallback','trusted_orcid_supplement']+(['exact_owned_bibliography_low_volume_targets'] if c else [])+(['new_verified_orcid_targets'] if d else [])+(['primary_owned_publication_identities'] if e else [])+(['primary_work_scoped_identity_targets'] if peng_doc else []),supplement_novel_associations=len(proposals)-len({(p['pi'],p['work']) for p in a['proposals']}))
    with gzip.open(OUT/'all-years-api-proposals.json.gz','wt') as f:json.dump(union,f,ensure_ascii=False)
    (OUT/'all-years-api-proposals.json').write_text(json.dumps(union,indent=1,ensure_ascii=False)+'\n')
    with (OUT/'all-years-api-source-works.jsonl.gz').open('wb') as f:
        for p in [source,OUT/'orcid-supplement/all-years-api-source-works.jsonl.gz']+([OUT/'missing-ids-supplement/all-years-api-source-works.jsonl.gz'] if c else [])+([OUT/'new-orcids-supplement/all-years-api-source-works.jsonl.gz'] if d else [])+([OUT/'new-identities-supplement/all-years-api-source-works.jsonl.gz'] if e else [])+([OUT/'peng-scope-supplement/all-years-api-source-works.jsonl.gz'] if peng_doc else []):
            with p.open('rb') as src:shutil.copyfileobj(src,f)
    print('Complete-window union',len(receipts),'PIs',union['calls'],'calls',len(proposals),'novel associations; supplement',union['supplement_novel_associations'])
if __name__=='__main__':main()

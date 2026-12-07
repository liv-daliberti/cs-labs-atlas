"""Query reviewed PI identities across the full requested 2016-2026 window."""
import csv
import gzip
import json
import os
from pathlib import Path

import atlas_paths as P
import oa_api
from cs_related_candidates import school_test
from pihier.common import NOT_PAPERS, TODAY, work_sha
from pihier.names import Name

ROOT=Path(os.environ['STONYBROOK_REPORT'])
MODE=os.environ.get('STONYBROOK_QUERY_MODE','')
ORCID_ONLY=MODE in ['orcid','new-orcids']
OUT=ROOT/(MODE+'-supplement') if MODE else ROOT
OUT.mkdir(exist_ok=True)


def main():
    bindings=json.loads(P.data('identity-bindings-school.json','stonybrook').read_text())
    pis=json.loads(P.data('pis.json','stonybrook').read_text())
    additional=json.loads((ROOT/'low-volume-author-decisions.json').read_text()) if MODE=='missing-ids' else {}
    only=json.loads(Path(os.environ['STONYBROOK_TARGET_FILE']).read_text()) if os.environ.get('STONYBROOK_TARGET_FILE') else None
    known={(r['pi'],r['openalex']) for r in csv.DictReader((ROOT/'papers.csv').open()) if r['openalex']}
    cl=oa_api.Client(cap=650,kind='stonybrook-full-2016-2026-inventory',floor=3000)
    at_school=school_test('stonybrook');receipts=[];proposals=[]
    with gzip.open(OUT/'all-years-api-source-works.jsonl.gz','wt') as retained:
        for p in pis:
            if only is not None and p['pi'] not in only:
                receipts.append(dict(pi=p['pi'],status='not_targeted_in_supplement'));continue
            if MODE=='missing-ids' and p['pi'] not in additional:
                receipts.append(dict(pi=p['pi'],status='not_targeted_in_low_volume_supplement'));continue
            ids=sorted(set(bindings.get(p['pi'],{}).get('openalex',[])+p.get('reviewedOpenAlex',[])))
            if MODE=='missing-ids':ids=additional[p['pi']]
            if ORCID_ONLY:ids=[]
            names=list(dict.fromkeys(p['names']+bindings.get(p['pi'],{}).get('aliases',[])))
            orcids=sorted({o.rsplit('/',1)[-1] for o in bindings.get(p['pi'],{}).get('orcid',[])+p.get('orcid',[])})
            if not ids and not orcids:
                receipts.append(dict(pi=p['pi'],status='no_reviewed_author_or_orcid_target'));continue
            matcher=Name(names);count=matches=new=0;cursor='*';error=None
            try:
                for _ in range(30):
                    filt=('author.id:'+'|'.join(a.rsplit('/',1)[-1] for a in ids) if ids else 'author.orcid:'+'|'.join(orcids))+',from_publication_date:2016-01-01,to_publication_date:2026-12-31'
                    doc,_headers=cl.get('works',dict(filter=filt,per_page=200,cursor=cursor),kind='owned-author-window')
                    works=(doc or {}).get('results') or []
                    for w in works:
                        count+=1
                        if w.get('type') in NOT_PAPERS or str(w.get('publication_date') or '')>TODAY:continue
                        authors=[a for a in w.get('authorships',[]) if ((a.get('author') or {}).get('id') in ids or (not ids and str((a.get('author') or {}).get('orcid') or '').rsplit('/',1)[-1] in orcids)) and at_school(a) and matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
                        if not authors:continue
                        matches+=1;retained.write(json.dumps(dict(pi=p['pi'],record=w),ensure_ascii=False)+'\n')
                        if (p['pi'],w['id']) in known:continue
                        proposals.append(dict(pi=p['pi'],work=w['id'],title=w.get('title'),doi=w.get('doi'),publication_date=w.get('publication_date'),created_date=w.get('created_date'),
                                              sha256=work_sha(w),url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),
                                              authorships=authors,record=w,post_snapshot=str(w.get('created_date') or '')[:10]>'2026-10-14'))
                        new+=1
                    cursor=((doc or {}).get('meta') or {}).get('next_cursor')
                    if not works or not cursor:break
                else:error='Pagination cap reached before exhaustion; retry required'
            except oa_api.OAError as exc:error=oa_api.redact(str(exc))
            receipts.append(dict(pi=p['pi'],status='checked' if error is None else 'api_partial',fetched=count,school_authorships=matches,novel_associations=new,error=error,query_author_ids=ids,query_orcids=orcids if not ids else [],query_window=['2016-01-01','2026-12-31']))
            (OUT/'all-years-api-proposals.json').write_text(json.dumps(dict(calls=cl.requests,credits=cl.used,remaining=cl.remaining,receipts=receipts,proposals=proposals),indent=1,ensure_ascii=False)+'\n')
            print(json.dumps(receipts[-1]),flush=True)
            if error:break
    (OUT/'all-years-api-proposals.json').write_text(json.dumps(dict(calls=cl.requests,credits=cl.used,remaining=cl.remaining,receipts=receipts,proposals=proposals),indent=1,ensure_ascii=False)+'\n')
    assert len(receipts)==len(pis) or any(r['status']=='api_partial' for r in receipts), 'Every PI must have a coverage receipt'
    with gzip.open(OUT/'all-years-api-proposals.json.gz','wt') as f:f.write((OUT/'all-years-api-proposals.json').read_text())
    print('Full-window novel associations',len(proposals),'API calls',cl.requests,flush=True)


if __name__=='__main__':main()

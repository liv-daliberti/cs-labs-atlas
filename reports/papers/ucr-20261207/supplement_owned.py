"""Check exact primary publication identifiers for the last UCR zero-admission labs."""
import gzip
import json
import os
from pathlib import Path

import oa_api
from pihier.common import norm_title
from pihier.names import Name

OUT=Path(os.environ['UCR_REPORT'])


def main():
    owned=json.loads((OUT/'sonali-owned-publications.json').read_text())
    client=oa_api.Client(cap=30,floor=3000,kind='ucr-primary-missing-paper-identifiers')
    output=OUT/'supplement-owned-records.json.gz'
    doc=json.load(gzip.open(output,'rt')) if output.exists() else dict(records=[],receipts=[])
    targets=[dict(pi='Bingyao Li',identifier='doi:10.1109/isca66397.2026.00075',title='ConServe: Contiguity-Preserving Memory Management for Multi-Turn LLM Serving.')]
    targets += [dict(pi='Sonali Chaturvedi',identifier='pmid:'+str(p['pmid']),title=p['title'])for p in owned['publications']if p['year']>=2016 and p.get('pmid')]
    targets += [dict(pi='Sonali Chaturvedi',identifier='title:'+p['title'],title=p['title'])for p in owned['publications']if p['year']>=2016 and not p.get('pmid')]
    have={r['identifier']for r in doc['receipts']}
    for target in targets:
        if target['identifier']in have:continue
        try:
            if target['identifier'].startswith('title:'):
                response,_=client.get('works',dict(search=target['title'],per_page=10),kind='primary-owned-exact-title')
                works=[w for w in (response or {}).get('results',[])if norm_title(w.get('title')or'')==norm_title(target['title'])]
            else:
                response,_=client.get('works/'+target['identifier'],kind='primary-owned-exact-identifier')
                works=[response]if response else[]
            matcher=Name([target['pi']]);matches=[]
            for w in works:
                authors=[a for a in w.get('authorships',[])if matcher.match(a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or'')]
                if len(authors)!=1:continue
                doc['records'].append(dict(target,record=w,compatible_authorship=authors[0]));matches.append(dict(work=w['id'],author=authors[0].get('author'),affiliations=authors[0].get('raw_affiliation_strings'),created_date=w.get('created_date'),title=w.get('title')))
            receipt=dict(target,matches=matches,status='matched'if matches else'not_found_or_ambiguous')
        except oa_api.OAError as exc:
            receipt=dict(target,status='lookup_failed',error=oa_api.redact(str(exc)))
        doc['receipts'].append(receipt);doc['calls_this_run']=client.requests
        with gzip.open(output.with_suffix('.tmp'),'wt')as f:json.dump(doc,f,ensure_ascii=False)
        output.with_suffix('.tmp').replace(output)
        print(json.dumps(receipt,ensure_ascii=False),flush=True)


if __name__=='__main__':main()

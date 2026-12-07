"""Resolve exact independently owned bibliography identifiers, preserving API originals."""
import gzip
import json
import os
from pathlib import Path
import oa_api
OUT=Path(os.environ['USC_REPORT'])
def main():
    path=OUT/'identifier-gap-responses.json.gz'
    saved=json.load(gzip.open(path,'rt')) if path.exists()else []
    seen={(r['pi'],r['doi'])for r in saved}
    client=oa_api.Client(cap=60,floor=3000,kind='usc-owned-identifier-resolution')
    for p in json.loads((OUT/'identifier-gap-targets.json').read_text()):
        for doi in p['dois']:
            if(p['pi'],doi)in seen:continue
            data,_=client.get('works',dict(filter='doi:https://doi.org/'+doi,per_page=5))
            saved.append(dict(pi=p['pi'],doi=doi,source=p.get('dblp')or p.get('source'),response=data))
            with gzip.open(path,'wt')as f:json.dump(saved,f,ensure_ascii=False)
            print(p['pi'],doi,[(w['id'],[(a['author']['id'],a.get('raw_author_name'))for a in w.get('authorships',[])])for w in data.get('results',[])],flush=True)
    print('Finished',len(saved),'owned identifier lookups; calls',client.requests,flush=True)
if __name__=='__main__':main()

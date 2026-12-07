"""Resolve missing UCR author identities through independently owned bibliography links."""
import base64
import collections
import gzip
import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import atlas_paths as P
import oa_api
from pihier.common import TODAY, ndoi, norm_title
from pihier.names import Name
from staged_fetch import Fetcher

OUT = Path(os.environ['UCR_REPORT'])
TARGETS = {'Bingyao Li': ('231/3378-1', 'https://libingyao.github.io/publications/'),
           'Jay Lim': ('219/9089', 'https://dongura.me/'),
           'Weizi Li': ('60/7775', 'https://weizi-li.github.io/')}


def main():
    kit = Fetcher(OUT/'owned-identity-captures.sqlite', deadline=time.time()+1000)
    people = json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons']
    pis = {p['pi']:p for p in json.loads(P.data('pis.json','ucr').read_text())}
    client = oa_api.Client(cap=80, floor=3000, kind='ucr-owned-bibliography-identity-recovery')
    originals, proofs, records, leads = [], {}, [], {}
    for name,(pid,root) in TARGETS.items():
        pid='https://dblp.org/pid/'+pid
        person=people[pid]
        queue=[root]; texts=[]; direct=False; sources=[]
        for url in queue:
            if len(sources)>=4:
                break
            r=kit.get(url)
            if r.get('status')!=200 or 'truncated' in (r.get('note') or ''):
                continue
            raw=r['body'];assert hashlib.sha256(raw).hexdigest()==r['sha256']
            soup=BeautifulSoup(r.get('decoded_body',raw),'html.parser')
            for tag in soup(['script','style','noscript']):tag.decompose()
            text=soup.get_text(' ',strip=True);texts.append(text)
            originals.append(dict(pi=name,url=url,sha256=r['sha256'],raw_base64=base64.b64encode(raw).decode(),text=text,at=r.get('at')))
            sources.append(dict(url=url,sha256=r['sha256'],quote=text[:350]))
            for a in soup.find_all('a',href=True):
                target=urljoin(r.get('final_url') or url,a['href'])
                if target.removesuffix('.html').rstrip('/')==pid:
                    direct=True
                if re.search('publications|papers|Fluidic City Lab',a.get_text(' ',strip=True),re.I) and target.startswith('http') and target not in queue:
                    queue.append(target)
        combined=norm_title(' '.join(texts))
        matches=[pub for pub in person['pubs'] if norm_title(pub['title']) and norm_title(pub['title']) in combined]
        assert direct or len(matches)>=2,('Owned bibliography not independently correlated',name,len(matches))
        proofs[name]=dict(pid=pid,direct_owned_link=direct,matched_titles=[p['title']for p in matches],sources=sources)
        names=pis[name]['names']+[re.sub(r'\s+\d{4}$','',n)for n in person['names']]
        matcher=Name(names);hits=collections.defaultdict(set)
        pubs=sorted([p for p in person['pubs'] if 2016<=int(p.get('year') or 0)<=2026],key=lambda p:-p['year'])
        dois=list(dict.fromkeys(ndoi(d)for p in pubs for d in p.get('dois',[])))[:10]
        for doi_batch in [dois]:
            response,_=client.get('works',dict(filter='doi:'+'|'.join('https://doi.org/'+d for d in doi_batch),per_page=200),kind='exact-owned-bibliography-doi-batch')
            for w in (response or {}).get('results',[]):
                doi=ndoi(w.get('doi'))
                if doi not in doi_batch or str(w.get('publication_date')or'')>TODAY:continue
                authors=[a for a in w.get('authorships',[])if matcher.match(a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or'')]
                if not authors:continue
                records.append(dict(pi=name,record=w,doi=doi,compatible_authorships=authors))
                for a in authors:
                    if (a.get('author')or{}).get('id'):hits[a['author']['id']].add(doi)
        leads[name]={aid:sorted(ds)for aid,ds in hits.items()}
        print(name,'owned title matches',len(matches),'direct link',direct,'author leads',leads[name],flush=True)
        with gzip.open(OUT/'owned-primary-originals.json.gz','wt')as f:json.dump(originals,f,ensure_ascii=False)
        with gzip.open(OUT/'owned-doi-identity-records.json.gz','wt')as f:json.dump(dict(calls=client.requests,remaining=client.remaining,records=records,leads=leads,owned_bibliographies=proofs),f,ensure_ascii=False)
        (OUT/'owned-bibliography-review.json').write_text(json.dumps(proofs,indent=2,ensure_ascii=False)+'\n')



if __name__=='__main__':main()

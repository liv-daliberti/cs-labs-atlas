"""Retain university-linked New Brunswick catalogue editions for roster review."""
import collections
import hashlib
import json
import os
import re
import time
import urllib.parse as U
from pathlib import Path

from bs4 import BeautifulSoup
import school_config as S
from staged_fetch import Fetcher

OUT=Path(os.environ['RUTGERS_REPORT'])
INDEX='https://www.rutgers.edu/academics/catalogs-archive-rutgers-new-brunswick'
ROUTE=re.compile(r'Programs of Study|Programs, Faculty|Computer Science 198|Mathematics 640|Statistics 960|Psychology 830|School of Engineering|School of Communication and Information|Electrical and Computer Engineering|Industrial.{0,15}(?:Systems )?Engineering|Biomedical Engineering|Academic Departments|Degree Programs|Administration and Faculty|^Faculty$|^Faculty and',re.I)

def main():
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+1200)
    pages=[]
    def get(url):
        host=U.urlsplit(url).hostname or ''
        assert host in {'www.rutgers.edu','catalogs.rutgers.edu'}
        assert S.host_use('rutgers',host)=='live'
        r=kit.get(url);p={k:r.get(k) for k in ['url','final_url','status','sha256','at','content_type','note']}
        if r.get('status')!=200 or 'truncated' in (r.get('note') or ''):pages.append(p);return None
        assert hashlib.sha256(r['body']).hexdigest()==r['sha256']
        soup=BeautifulSoup(r.get('decoded_body',r['body']),'html.parser')
        for tag in soup(['script','style','noscript']):tag.decompose()
        p['text']=soup.get_text(' ',strip=True);p['links']=[dict(label=a.get_text(' ',strip=True),url=U.urldefrag(U.urljoin(r.get('final_url') or url,a['href']))[0]) for a in soup.find_all('a',href=True)]
        pages.append(p);return p
    index=get(INDEX)
    if index:
        roots=[a for a in index['links'] if re.search(r'/nb-ug_(?:1517|1719|2022|2224|2425)/',a['url'])]
        roots=list({a['url']:a for a in roots}.values())
        for root in roots:
            prefix=re.search(r'https?://[^/]+/generated/nb-ug_\d+/',root['url']).group()
            todo=collections.deque([root['url']]);seen=set()
            while todo and len(seen)<24:
                url=todo.popleft()
                if url in seen:continue
                seen.add(url);p=get(url)
                if p:
                    p['edition_link']=root
                    prefix=re.search(r'https?://[^/]+/generated/nb-ug_\d+/',p.get('final_url') or url).group()
                    todo.extend(a['url'] for a in p['links'] if a['url'].startswith(prefix) and ROUTE.search(a['label']) and a['url'] not in seen)
            print(root['label'],len(seen),'pages',flush=True)
    (OUT/'catalogue-source-pages.json').write_text(json.dumps(pages,ensure_ascii=False,indent=1)+'\n')
    print('Catalogue collection complete',len(pages),flush=True)

if __name__=='__main__':main()

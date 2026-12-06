"""Follow exact faculty-name links omitted by the generic roster source records."""
import concurrent.futures as cf
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse as U
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import school_config as S
from oa_identity_candidates import name_match
from pihier.names import byline_name
from staged_fetch import Fetcher

OUT=Path(os.environ['TAU_REPORT'])
SKIP=re.compile(r'dblp\.|orcid\.|scholar\.|linkedin\.|facebook\.|twitter\.|scopus\.|researchgate\.|mailto:',re.I)
CV=re.compile(r'\bcv\b|curriculum|vitae|resum[eé]|biography|about me',re.I)
HOME=re.compile(r'^(?:personal\s+)?(?:web\s*site|home\s*page|web\s*page|homepage|personal\s+page|website|site)$',re.I)


def main():
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+850);lock=threading.Lock()
    pis=json.loads(P.data('pis.json','tau').read_text());bindings=json.loads(P.reviewed_path('identity-bindings-school.json','tau',code=OUT.parents[2]).read_text())
    def get(url):
        url=U.urldefrag(url)[0]
        if url.startswith('http://www.cs.tau.ac.il/'):url='https://'+url[len('http://'):]
        if S.host_use('tau',U.urlsplit(url).hostname or '')!='live' or SKIP.search(url):return dict(url=url,status=None,note='source policy',body=b'')
        return kit.get(url)
    def work(p):
        name=p['pi'];names=p['names']+bindings.get(name,{}).get('aliases',[]);basis=(p.get('piBasis') or {}).get('url');pages=[]
        if not basis:return dict(pi=name,pages=[])
        first=get(basis)
        if first.get('status')!=200:return dict(pi=name,pages=[])
        soup=BeautifulSoup(first['body'],'html.parser');urls=[]
        for a in soup.find_all('a',href=True):
            label=re.sub(r'^(?:Prof\.|Dr\.|Professor|פרופ[׳\x27]?|דר[׳\x27]?)\s*','',a.get_text(' ',strip=True),flags=re.I)
            if any(name_match(n,byline_name(label),strict=True) for n in names):
                url=U.urldefrag(U.urljoin(first.get('final_url') or basis,a['href']))[0]
                if url.startswith('http') and not SKIP.search(url):urls.append((url,0))
        seen=set()
        for url,depth in list(dict.fromkeys(urls))[:2]:
            urls.append((url,depth))
        queue=list(dict.fromkeys(urls))[:2]
        for url,depth in queue:
            if url in seen or len(seen)>=7:continue
            seen.add(url);r=get(url);item={k:r.get(k) for k in ['url','final_url','status','sha256','at','note','content_type']};item['ownership']='exact faculty-name link on '+basis
            if r.get('status')==200 and 'truncated' not in (r.get('note') or ''):
                assert hashlib.sha256(r['body']).hexdigest()==r['sha256']
                if r['body'].startswith(b'%PDF'):
                    t=subprocess.run(['pdftotext','-q','-','-'],input=r['body'],capture_output=True,timeout=90).stdout.decode('utf8','replace')
                else:
                    page=BeautifulSoup(r['body'],'html.parser')
                    for tag in page(['script','style','noscript']):tag.decompose()
                    t=page.get_text(' ',strip=True)
                    if depth<2:
                        found=[]
                        for a in page.find_all('a',href=True):
                            target=U.urldefrag(U.urljoin(r.get('final_url') or url,a['href']))[0];label=a.get_text(' ',strip=True)
                            if not target.startswith('http') or SKIP.search(target):continue
                            if CV.search(label+' '+U.urlsplit(target).path) or HOME.fullmatch(label):found.append((target,depth+1))
                        queue.extend(list(dict.fromkeys(found))[:3])
                item['text']=' '.join(t.split())
            pages.append(item)
        result=dict(pi=name,pages=pages)
        with lock:
            with (OUT/'history-followed-results.jsonl').open('a') as f:f.write(json.dumps(result,ensure_ascii=False)+'\n')
        return dict(pi=name,followed=len(pages))
    have=set()
    if (OUT/'history-followed-results.jsonl').exists():have={json.loads(l)['pi'] for l in (OUT/'history-followed-results.jsonl').read_text().splitlines() if l.strip()}
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(work,[p for p in pis if p['pi'] not in have]):print(json.dumps(result),flush=True)


if __name__=='__main__':main()

"""Recover owned faculty-history/CV evidence for every native Tel Aviv PI."""
import concurrent.futures as cf
import gzip
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse as U
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import faculty_periods as FP
import school_config as S
from periods_school import DBLP_URL_SKIP
from staged_fetch import Fetcher

OUT=Path(os.environ['TAU_REPORT'])
SKIP=re.compile(r'dblp\.|orcid\.|scholar\.|linkedin\.|facebook\.|twitter\.|researchgate\.|scopus\.|youtube\.|wikidata\.|doi\.org|mailto:',re.I)
CV=re.compile(r'\bcv\b|curriculum|vitae|resum[eé]|academic.{0,10}(?:history|appointments)|biography|about me',re.I)
HOME=re.compile(r'^(?:personal\s+)?(?:web\s*site|home\s*page|web\s*page|homepage|personal\s+page|website|site)$',re.I)


def main():
    native=json.loads(P.data('pis.json','tau').read_text())
    names={p['pi'] for p in native}
    faculty={x['name']:x for x in json.loads(P.data('census-faculty.json','tau').read_text())['faculty']}
    for x in json.loads(P.data('census-additions.json','tau').read_text()):
        if x['name'] in names and x['name'] not in faculty:faculty[x['name']]=x
    bindings=json.loads(P.reviewed_path('identity-bindings-school.json','tau',code=OUT.parents[2]).read_text())
    archive=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons']
    original=sqlite3.connect(P.data('school-captures.sqlite','tau').as_uri()+'?mode=ro',uri=True)
    stored={r[0]:r for r in original.execute('select url,status,sha256,content_type,raw_zlib,fetched_at from live')}
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+1200)
    with kit.db_lock:
        for row in original.execute('select host,fetched_at,status,body from robots'):kit.con.execute('insert or ignore into robots values (?,?,?,?)',row)
        for row in original.execute('select host,at,why from blocked'):kit.con.execute('insert or ignore into blocked values (?,?,?)',row)
        kit.con.commit();kit.blocked.update(h for h, in kit.con.execute('select host from blocked'))
    FP.SCHOOL['tau']='(?i:'+S.aff('tau')+')'
    lock=threading.Lock()
    def get(url):
        url=U.urldefrag(url)[0]
        cached=kit.cached(url)
        if cached and cached[2]==200:
            return kit.get(url)
        if url.startswith('http://www.cs.tau.ac.il/'):
            url='https://'+url[len('http://'):]
        if url in stored and stored[url][1]==200:
            u,st,sha,ct,raw,at=stored[url];body=zlib.decompress(raw)
            assert hashlib.sha256(body).hexdigest()==sha
            return dict(url=u,final_url=u,status=st,sha256=sha,content_type=ct,body=body,at=at,note='retained original school capture')
        host=U.urlsplit(url).hostname or ''
        if SKIP.search(url) or S.host_use('tau',host)!='live':return dict(url=url,status=None,note='source host policy',body=b'')
        return kit.get(url)
    def work(p):
        name=p['pi'];x=faculty.get(name,{})
        roots=[x.get('profile_url'),(p.get('piBasis') or {}).get('url')]
        for pid in bindings.get(name,{}).get('dblp',[])+p.get('dblp',[]):
            roots += [u for u in archive.get(pid,{}).get('urls',[]) if not DBLP_URL_SKIP.search(u)]
        roots=list(dict.fromkeys(u for u in roots if u and u.startswith('http') and not SKIP.search(u)))[:3]
        queue=[(u,0,'owned_profile_or_bibliography_homepage') for u in roots]
        seen=set();pages=[];candidates=[]
        for url,depth,kind in queue:
            if url in seen or len(seen)>=9:continue
            seen.add(url)
            r=get(url);item={k:r.get(k) for k in ['url','final_url','status','sha256','at','content_type','note']};item['kind']=kind
            if r.get('status')!=200:
                pages.append(item);continue
            body=r['body'];assert hashlib.sha256(body).hexdigest()==r['sha256']
            if 'truncated' in (r.get('note') or ''):
                pages.append(dict(item,note='truncated body not used as appointment evidence'));continue
            if 'pdf' in (r.get('content_type') or '') or body.startswith(b'%PDF'):
                run=subprocess.run(['pdftotext','-q','-enc','UTF-8','-','-'],input=body,capture_output=True,timeout=90)
                text=run.stdout.decode('utf8','replace') if run.returncode==0 else ''
            else:
                soup=BeautifulSoup(body,'html.parser')
                for tag in soup(['script','style','noscript']):tag.decompose()
                text=soup.get_text(' ',strip=True)
                if depth<2:
                    links=[]
                    for a in soup.find_all('a',href=True):
                        label=' '.join(a.get_text(' ').split());target=U.urldefrag(U.urljoin(r.get('final_url') or url,a['href']))[0]
                        if not target.startswith('http') or SKIP.search(target):continue
                        if CV.search(label+' '+U.urlsplit(target).path) and not re.search(r'/news|/events|privacy|terms|admissions',target,re.I):links.append((target,depth+1,'linked_cv_or_biography'))
                        elif depth==0 and HOME.fullmatch(label):links.append((target,depth+1,'profile_linked_homepage'))
                    queue.extend(list(dict.fromkeys(links))[:3])
            text=' '.join(text.split());item['text']=text
            # Both exact machine proposals and wider context are leads only.
            for start,end,quote,pattern in FP.candidates(text,'tau'):
                candidates.append(dict(start=start,end=end,quote=quote,pattern=pattern,url=url,sha256=r['sha256'],observedAt=r.get('at')))
            contexts=[]
            for m in re.finditer(r'(?i)academic appointments|academic positions|employment|professional experience|joined.{0,80}tel.?aviv|tel.?aviv.{0,100}(?:since|professor)|professor.{0,120}tel.?aviv',text):
                fragment=text[max(0,m.start()-100):m.end()+450]
                if re.search(r'\b(?:19|20)\d\d\b',fragment):contexts.append(fragment)
            item['history_contexts']=contexts[:15];pages.append(item)
        result=dict(pi=name,roots=roots,pages=pages,candidates=candidates)
        with lock:
            with (OUT/'history-results.jsonl').open('a') as f:f.write(json.dumps(result,ensure_ascii=False)+'\n')
        return dict(pi=name,pages=len(pages),candidates=len(candidates),contexts=sum(len(p.get('history_contexts',[])) for p in pages))
    have=set()
    if (OUT/'history-results.jsonl').exists():
        previous=[]
        for line in (OUT/'history-results.jsonl').read_text().splitlines():
            try:previous.append(json.loads(line))
            except json.JSONDecodeError:pass
        have={r['pi'] for r in previous}
        if '--retry-transport' in sys.argv:
            have -= {r['pi'] for r in previous if any('robots.txt disallows (status -1)' in (p.get('note') or '') for p in r['pages'])}
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(work,[p for p in native if p['pi'] not in have]):print(json.dumps(result),flush=True)
    print('History search finished',flush=True)


if __name__=='__main__':main()

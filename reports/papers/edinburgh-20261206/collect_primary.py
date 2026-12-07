"""Retain public institutional profiles and their explicitly linked biographies/CVs."""
import csv, hashlib, json, os, re, sqlite3, subprocess, time, urllib.parse as U
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
import school_config as S
from staged_fetch import Fetcher

OUT=Path(os.environ['EDINBURGH_REPORT'])
SKIP=re.compile(r'dblp\.|orcid\.|scholar\.|linkedin\.|facebook\.|twitter\.|researchgate\.|scopus\.|doi\.org|mailto:',re.I)
def main():
    ps=json.loads(P.data('pis.json','edinburgh').read_text())
    proposals=json.loads((OUT/'identity-proposals.json').read_text())
    targets=set(proposals['ambiguous'])|set(proposals['unmatched'])|{'Iain Murray','Bjoern Franke','Alexandra Birch-Mayne','Andrea Weisse','Ram Ramamoorthy','Don Sannella'}
    targets.update(json.loads((OUT/'primary-seeds.json').read_text()))
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+1500)
    original=sqlite3.connect(P.data('school-captures.sqlite','edinburgh').as_uri()+'?mode=ro',uri=True)
    for row in original.execute('select host,fetched_at,status,body from robots'):kit.con.execute('insert or ignore into robots values (?,?,?,?)',row)
    for row in original.execute('select host,at,why from blocked'):kit.con.execute('insert or ignore into blocked values (?,?,?)',row)
    kit.con.commit();kit.blocked.update(h for h, in kit.con.execute('select host from blocked'))
    pages=[]
    for p in sorted(ps,key=lambda p:p['pi']):
        if p['pi'] not in targets:continue
        slug=p['pi'].lower().replace('.','').replace(' ','-').replace('’','').replace("'",'')
        seeds=json.loads((OUT/'primary-seeds.json').read_text())
        if '--owned-homepages' in __import__('sys').argv:
            queue=[(u,0,'official_linked_homepage') for u in seeds.get(p['pi'],[])]
        else:
            queue=[('https://www.research.ed.ac.uk/en/persons/'+slug+'/',0,'official_profile')]
        seen=set();found=[]
        for url,depth,kind in queue:
            url=U.urldefrag(url)[0]
            if url in seen or len(seen)>=7:continue
            seen.add(url);host=U.urlsplit(url).hostname or ''
            if S.host_use('edinburgh',host)!='live' or SKIP.search(url):continue
            r=kit.get(url);item={k:r.get(k) for k in ['url','final_url','status','sha256','at','content_type','note']};item['kind']=kind
            if r.get('status')==200 and 'truncated' not in (r.get('note') or ''):
                b=r['body'];assert hashlib.sha256(b).hexdigest()==r['sha256']
                if b.startswith(b'%PDF') or 'pdf' in (r.get('content_type') or ''):
                    run=subprocess.run(['pdftotext','-q','-enc','UTF-8','-','-'],input=b,capture_output=True,timeout=90);t=run.stdout.decode('utf8','replace')
                else:
                    soup=BeautifulSoup(b,'html.parser')
                    for tag in soup(['script','style','noscript']):tag.decompose()
                    t=soup.get_text(' ',strip=True)
                    item['bibliographic_links']=[a['href'] for a in soup.select('a[href]') if re.search(r'dblp[^/]*\.[^/]+/pid/',a['href'])]
                    item['owned_orcid_links']=list(dict.fromkeys(a['href'] for a in soup.select('a[href]') if 'orcid.org/' in a['href']))
                    if depth<2:
                        for meta in soup.select('meta[http-equiv]'):
                            if meta.get('http-equiv','').lower()=='refresh':
                                match=re.search(r'url\s*=\s*[\x27\x22]?([^\x27\x22]+)',meta.get('content',''),re.I)
                                if match:queue.append((U.urljoin(url,match.group(1).strip()),depth+1,'official_linked_homepage'))
                        for a in soup.select('a[href]'):
                            label=' '.join(a.get_text(' ').split());u=U.urljoin(r.get('final_url') or url,a['href'])
                            if u.startswith('http://'):u='https://'+u[7:]
                            if not u.startswith('https://') or SKIP.search(u):continue
                            if depth==0 and re.search(r'publications|research papers',label,re.I):queue.append((u,depth+1,'linked_publication_list'))
                            if re.search(r'\bcv\b|curriculum|vitae|biography|about me',label+' '+U.urlsplit(u).path,re.I):queue.append((u,depth+1,'linked_cv_or_biography'))
                            elif depth==0 and (re.fullmatch(r'(?:personal )?(?:web ?site|home ?page)',label,re.I) or ('research.ed.ac.uk' in url and 'homepages.inf.ed.ac.uk' in u)):queue.append((u,depth+1,'official_linked_homepage'))
                item['text']=' '.join(t.split());pages.append(dict(pi=p['pi'],kind=kind,url=url,sha256=r['sha256']))
            found.append(item)
        with (OUT/'history-extra-results.jsonl').open('a') as f:f.write(json.dumps(dict(pi=p['pi'],pages=found),ensure_ascii=False)+'\n')
        print(json.dumps(dict(pi=p['pi'],pages=[dict(status=x['status'],url=x['url'],length=len(x.get('text',''))) for x in found])),flush=True)
    # Existing successful history pages are equally valid source-navigation evidence.
    for line in (OUT/'history-results.jsonl').read_text().splitlines():
        r=json.loads(line)
        for p in r['pages']:
            if p.get('status')==200:pages.append(dict(pi=r['pi'],kind='official_linked_homepage',url=p['url'],sha256=p['sha256']))
    with (OUT/'primary-source-pages.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['pi','kind','url','sha256']);w.writeheader();w.writerows(pages)

if __name__=='__main__':main()

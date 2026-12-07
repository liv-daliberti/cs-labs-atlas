"""Recover owned faculty-history/CV evidence for every native USC PI."""
import concurrent.futures as cf
import collections
import csv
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
import school_web as W
import school_config as S
from periods_school import DBLP_URL_SKIP
from staged_fetch import Fetcher

OUT=Path(os.environ['USC_REPORT'])
SKIP=re.compile(r'dblp\.|orcid\.|scholar\.|linkedin\.|facebook\.|twitter\.|researchgate\.|scopus\.|youtube\.|wikidata\.|doi\.org|mailto:',re.I)
CV=re.compile(r'(?:\bcv\b|(?:^|[/_.-])cv(?:[/_.-]|$))|\bvita\b|curriculum\s+vitae|\bvitae\b|resum[eé]|academic.{0,10}(?:history|appointments)|\bbio\b|biography|about(?: me)?|\bpublications?\b',re.I)
HOME=re.compile(r'^(?:personal\s+)?(?:web\s*site|home\s*page|web\s*page|homepage|personal\s+page|website|site)$',re.I)


def main():
    native=json.loads(P.data('pis.json','usc').read_text())
    target=os.environ.get('USC_HISTORY_TARGET_FILE')
    if target:
        selected=set(json.loads(Path(target).read_text()))
        native=[p for p in native if p['pi'] in selected]
    aliases=json.loads((OUT/'name-aliases.json').read_text())
    for p in native:p['names']=list(dict.fromkeys(p['names']+aliases.get(p['pi'],{}).get('aliases',[])))
    names={p['pi'] for p in native}
    faculty={x['name']:x for x in json.loads(P.data('census-faculty.json','usc').read_text())['faculty']}
    additions=P.data('census-additions.json','usc')
    for x in json.loads(additions.read_text()) if additions.exists() else []:
        if x['name'] in names and x['name'] not in faculty:faculty[x['name']]=x
    binding_path=P.reviewed_path('identity-bindings-school.json','usc',code=OUT.parents[2])
    bindings=json.loads(binding_path.read_text()) if binding_path.exists() else {}
    research=json.loads((OUT/'review-decisions.json').read_text())
    for name,decision in research.items():
        bindings.setdefault(name,{}).setdefault('dblp',decision.get('dblp',[]))
    archive_path=OUT/'dblp-persons.json.gz' if (OUT/'dblp-targets.sha256').exists() else P.data('dblp-dump-persons-school.json.gz','usc')
    archive=json.load(gzip.open(archive_path,'rt'))['persons'] if archive_path.exists() else {}
    original=sqlite3.connect(P.data('school-captures.sqlite','usc').as_uri()+'?mode=ro',uri=True)
    stored={r[0]:r for r in original.execute('select url,status,sha256,content_type,raw_zlib,fetched_at from live')}
    archived={r[0]:r for r in original.execute('select capture_url,http_status,sha256,raw_zlib from captures')}
    listing_path=P.data('listings-captures.sqlite','usc')
    if listing_path.exists():
        listings=sqlite3.connect(listing_path.as_uri()+'?mode=ro',uri=True)
        archived.update({r[0]:r for r in listings.execute('select capture_url,http_status,sha256,raw_zlib from captures')})
    kit=Fetcher(OUT/'history-captures.sqlite',deadline=time.time()+1200)
    with kit.db_lock:
        for row in original.execute('select host,fetched_at,status,body from robots'):kit.con.execute('insert or ignore into robots values (?,?,?,?)',row)
        for row in original.execute('select host,at,why from blocked'):kit.con.execute('insert or ignore into blocked values (?,?,?)',row)
        kit.con.commit();kit.blocked.update(h for h, in kit.con.execute('select host from blocked'))
    for host in []:
        if host not in kit.blocked:kit.block(host,'Charter source-access hold; redirects must not bypass it')
    FP.SCHOOL['usc']='(?i:'+S.aff('usc')+')'
    lock=threading.Lock()
    def get(url):
        url=U.urldefrag(url)[0]
        cached=kit.cached(url)
        if cached and cached[2]==200:
            return kit.get(url)
        if url in stored and stored[url][1]==200:
            u,st,sha,ct,raw,at=stored[url];body=zlib.decompress(raw)
            assert hashlib.sha256(body).hexdigest()==sha
            return dict(url=u,final_url=u,status=st,sha256=sha,content_type=ct,body=body,decoded_body=W.body(raw),at=at,note='retained original school capture')
        host=U.urlsplit(url).hostname or ''
        if host=='web.archive.org':
            row=archived.get(url)
            if row and row[1]==200:
                u,st,sha,raw=row;body=zlib.decompress(raw)
                assert hashlib.sha256(body).hexdigest()==sha
                return dict(url=u,final_url=u,status=st,sha256=sha,content_type='text/html',body=body,decoded_body=W.body(raw),at=None,note='retained original dated school capture')
            return dict(url=url,status=None,note='New archive requests require the dedicated shared-clock collector',body=b'')
        if host in set():return dict(url=url,status=None,note='Charter CS host use=none; retained positives only',body=b'')
        if SKIP.search(url) or S.host_use('usc',host)!='live':return dict(url=url,status=None,note='source host policy',body=b'')
        return kit.get(url)
    def work(p):
        name=p['pi'];x=faculty.get(name,{})
        roots=[x.get('profile_url'),(p.get('lab') or {}).get('url'),(p.get('piBasis') or {}).get('url')]
        extra=OUT/'identity-primary-targets.json'
        if extra.exists():roots=roots[:1]+[r['url'] for r in json.loads(extra.read_text()) if r['pi']==name]+roots[1:]
        for pid in bindings.get(name,{}).get('dblp',[])+p.get('dblp',[]):
            roots += [u for u in archive.get(pid,{}).get('urls',[]) if not DBLP_URL_SKIP.search(u)]
        # Unbound candidates are discovery leads only. School-owned homepages
        # of a uniquely name-compatible official-dump profile can reveal a CV;
        # neither an identifier nor an appointment is accepted by this crawl.
        from oa_identity_candidates import name_match
        matches=[per for per in archive.values() if not per.get('disambiguation') and any(name_match(n,m,strict=True) for n in p['names'] for m in per['names'])]
        school_matches=[per for per in matches if any((U.urlsplit(u).hostname or '').endswith(('.usc.edu','.isi.edu')) for u in per.get('urls',[]))]
        if len(school_matches)==1:
            roots += [u for u in school_matches[0].get('urls',[]) if (U.urlsplit(u).hostname or '').endswith(('.usc.edu','.isi.edu'))]
        linkfile=OUT/'publication-source-links.csv'
        if linkfile.exists():
            owned=[r['target_url'] for r in csv.DictReader(linkfile.open()) if r['pi']==name and re.search(r'homepage|home page|personal|website|curriculum vitae|\bcv\b',r['anchor'],re.I) and r['source_url'].rstrip('/') == str(x.get('profile_url') or '').rstrip('/')]
            roots=roots[:1]+owned+roots[1:]
        roots=list(dict.fromkeys(u for u in roots if u and u.startswith('http') and not SKIP.search(u)))
        roots=sorted(enumerate(roots),key=lambda pair:(bool(re.search(r'/directory/faculty/?$|/people/?$',pair[1])),pair[0]))
        roots=[u for _,u in roots][:8]
        queue=[(u,0,'owned_profile_or_bibliography_homepage') for u in roots]
        seen=set();pages=[];candidates=[]
        for url,depth,kind in queue:
            if url in seen or len(seen)>=int(os.environ.get('USC_HISTORY_MAX_PAGES','18')):continue
            seen.add(url)
            r=get(url);item={k:r.get(k) for k in ['url','final_url','status','sha256','at','content_type','note']};item['kind']=kind
            if r.get('status')!=200:
                pages.append(item);continue
            body=r['body'];assert hashlib.sha256(body).hexdigest()==r['sha256']
            body=r.get('decoded_body',body)
            if 'truncated' in (r.get('note') or ''):
                pages.append(dict(item,note='truncated body not used as appointment evidence'));continue
            generic=False
            if 'pdf' in (r.get('content_type') or '') or body.startswith(b'%PDF'):
                run=subprocess.run(['pdftotext','-q','-enc','UTF-8','-','-'],input=body,capture_output=True,timeout=90)
                text=run.stdout.decode('utf8','replace') if run.returncode==0 else ''
            else:
                soup=BeautifulSoup(body,'html.parser')
                for tag in soup(['script','style','noscript']):tag.decompose()
                text=soup.get_text(' ',strip=True)
                generic=any(re.search(r'/directory/faculty/?$|/people/(?:index\.html)?$|/faculty/(?:index\.html)?$|faculty-directory\.html|/people/academic|/academic\.html|/staff_faculty|/our-team|/people/professors/?$|full_time_faculty|/people-pages/faculty/?$|/staff-directory(?:[/?]|$)|tenured-and-tenure-track-faculty|/about/leadership|/about-rbs/|/gradfaculty(?:[/?]|$)',target,re.I) for target in [url,r.get('final_url') or url])
                if depth<3:
                    links=[]
                    if generic:
                        for card in soup.select('div.c--person-card'):
                            heading=card.find(['h2','h3','h4'])
                            if heading and any(name_match(n,heading.get_text(' ',strip=True),strict=True) for n in p['names']):
                                for anchor in card.find_all('a',href=True):
                                    target=U.urldefrag(U.urljoin(r.get('final_url') or url,anchor['href']))[0]
                                    if target.startswith('http') and not SKIP.search(target):
                                        links.append((target,depth+1,'official_exact_named_faculty_card_link'))
                    for a in soup.find_all('a',href=True):
                        label=' '.join(a.get_text(' ').split());target=U.urldefrag(U.urljoin(r.get('final_url') or url,a['href']))[0]
                        if not target.startswith('http') or SKIP.search(target) or re.search(r'/about/|/academic-programs/|/student-resources/|/admission/|/research/centers',target,re.I):continue
                        if generic:
                            if any(name_match(n,label,strict=True) for n in p['names']):links.append((target,depth+1,'official_named_faculty_link'))
                            continue
                        parent_text=a.parent.get_text(' ',strip=True)
                        owned_cv_context=len(parent_text)<350 and bool(CV.search(parent_text)) and U.urlsplit(target).path.lower().endswith('.pdf')
                        pdf_version=U.urlsplit(target).path.lower().endswith('.pdf') and bool(re.search(r'PDF version',a.parent.get_text(' ',strip=True),re.I))
                        if (CV.search(label+' '+U.urlsplit(target).path) or pdf_version or owned_cv_context) and not re.search(r'/news|/events|privacy|terms|admissions|/academics/|/undergraduate/|/graduate/|/courses/',target,re.I):links.append((target,depth+1,'linked_cv_or_biography'))
                        elif depth<=1 and (HOME.fullmatch(label) or re.search(r'(?:Web(?:site)?|Homepage)\s*:',a.parent.get_text(' ',strip=True)[:60],re.I) or re.fullmatch(r'external\s+page',label,re.I)):
                            links.append((target,depth+1,'profile_linked_homepage'))
                    links=sorted(dict.fromkeys(links),key=lambda link:(0 if U.urlsplit(link[0]).path.lower().endswith('.pdf') else 1 if re.search(r'(?:^|[/_.-])cv(?:[/_.-]|$)',U.urlsplit(link[0]).path,re.I) else 2))
                    queue.extend(links[:3])
            text=' '.join(text.split());item['text']=text
            if generic:
                item['history_contexts']=[];pages.append(item);continue
            # Both exact machine proposals and wider context are leads only.
            for start,end,quote,pattern in FP.candidates(text,'usc'):
                candidates.append(dict(start=start,end=end,quote=quote,pattern=pattern,url=url,sha256=r['sha256'],observedAt=r.get('at')))
            contexts=[]
            for m in re.finditer(r'(?i)academic appointments|academic positions|employment|professional experience|joined.{0,80}(?:USC|University of Southern California)|(?:USC|University of Southern California).{0,100}(?:since|director|leader|professor)|(?:director|group leader|professor).{0,120}(?:USC|University of Southern California)',text):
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
        if '--retry-retained-archives' in sys.argv:
            have-={r['pi'] for r in previous if any((p.get('url') or '').startswith('https://web.archive.org/') and p.get('status')!=200 for p in r['pages'])}
        if '--retry-transport' in sys.argv:
            have -= {r['pi'] for r in previous if any('robots.txt disallows (status -1)' in (p.get('note') or '') for p in r['pages'])}
    if '--retry-improved-navigation' in sys.argv:have=set()
    missing=collections.Counter()
    listed={p['pi']:{l['year'] for l in p['listings']} for p in native}
    for row in csv.DictReader((OUT/'papers.csv').open()) if (OUT/'receipt.json').exists() else []:
        if row['pi'] in listed and int(row['year']) not in listed[row['pi']] and row['affiliation_status']=='usc_authorship':missing[row['pi']]+=1
    proposals=json.loads((OUT/'identity-proposals.json').read_text()) if (OUT/'receipt.json').exists() else dict(unmatched=list(names))
    unmatched=set(proposals['unmatched'])
    
    native.sort(key=lambda p:(0 if not p['counts']['labPapers'] else 1 if p['pi'] in unmatched else 2,-missing[p['pi']],p['pi']))
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(work,[p for p in native if p['pi'] not in have]):print(json.dumps(result),flush=True)
    print('History search finished',flush=True)


if __name__=='__main__':main()

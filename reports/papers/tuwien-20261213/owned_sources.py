"""Export original faculty-owned publication lists and their paper links.

This source inventory does not approve paper genre, appointment or affiliation.
Group-page links stay explicitly unassigned to a single person's bibliography.
"""
import base64
import collections
import csv
import gzip
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import atlas_paths as P
from pi_hierarchy import toks

out = Path(os.environ['TU_REPORT'])
out.mkdir(parents=True, exist_ok=True)
pis = json.loads((out / 'before-pis.json').read_text())
census = json.loads((out / 'before-census-faculty.json').read_text())['faculty']
by_name = {p['name']:p for p in census}
candidates = collections.defaultdict(list)
for db_name, table in [('labpage-audit-captures.sqlite','captures'), ('school-captures.sqlite','live')]:
    path = P.data(db_name, 'tuwien')
    if not path.exists(): continue
    con = sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    query = ('select url,final_url,sha256,content,fetched_at,status from captures' if table=='captures' else
             'select url,url,sha256,raw_zlib,fetched_at,status from live')
    for url,final,sha,body,fetched,status in con.execute(query):
        if status!=200 or not body: continue
        try: raw=zlib.decompress(body)
        except zlib.error: raw=body
        if hashlib.sha256(raw).hexdigest()!=sha: continue
        candidates[(final or url).rstrip('/')].append(dict(url=url,final_url=final or url,sha256=sha,raw=raw,fetched_at=fetched,store=str(path)))
    con.close()
review_root=out.parent/'independent-identity'
if (review_root/'owned-profile-originals.json.gz').exists():
    originals=json.load(gzip.open(review_root/'owned-profile-originals.json.gz','rt'))
    observations=json.loads((review_root/'owned-profile-observations.json').read_text())
    for record in observations:
        raw=base64.b64decode(originals[record['sha256']]['raw_base64'])
        assert hashlib.sha256(raw).hexdigest()==record['sha256']
        candidates[record['url'].rstrip('/')].append(dict(url=record['url'],final_url=record['capture_url']or record['final_url'],sha256=record['sha256'],raw=raw,fetched_at=record['fetched_at'],store=str(review_root/'owned-profile-originals.json.gz')))
rows=[];nonpapers=[];summary=[];sources={} 
for pi in pis:
    name=pi['pi'];profile=by_name[name].get('profile_url') or (pi.get('lab')or{}).get('url')
    options=candidates.get((profile or '').rstrip('/'),[])
    if not options:
        summary.append(dict(pi=name,profile_url=profile,status='original_profile_not_retained',papers=0));continue
    source=max(options,key=lambda x:x['fetched_at']or'')
    raw=source.pop('raw');sha=source['sha256'];sources[sha]=raw
    html=gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
    soup=BeautifulSoup(html,'html.parser')
    name_tokens=toks(name)
    own_heading=(any(toks(h.get_text(' ',strip=True))==name_tokens for h in soup.select('h1,h2')) or toks((soup.title.get_text(' ',strip=True)if soup.title else '').split('—')[0])==name_tokens)
    profile_links=[]
    for a in soup.select('a[href]'):
        href=urljoin(source['final_url'],a['href'])
        if any(x in href for x in ['orcid.org/','dblp.org/pid/','dblp.uni-trier.de/pid/','publ','/cv','CV','arxiv.org/a/']):
            profile_links.append(dict(url=href,quote=a.get_text(' ',strip=True)))
    heads=[h for h in soup.select('h1,h2')if h.get_text(' ',strip=True)=='Publications']
    section=None
    if own_heading and heads:
        control=heads[-1].parent.get('aria-controls')
        if control: section=soup.find(id=control)
    n=0;all_years=collections.Counter()
    if section:
        for item in section.find_all('li'):
            title_node=item.find('strong')
            if not title_node: continue
            citation=item.get_text(' ',strip=True)
            # The APA year belongs to the initial author/date clause, before the title.
            prefix=citation.split(title_node.get_text(' ',strip=True),1)[0]
            year_match=re.search(r'\((\d{4})[a-z]?\)',prefix)
            if not year_match: continue
            year=int(year_match[1]);all_years[year]+=1
            if not 2016<=year<=2026: continue
            title=title_node.get_text(' ',strip=True)
            links=list(dict.fromkeys(urljoin(source['final_url'],a['href'])for a in item.select('a[href]')))
            if not links: continue
            dois=[u for u in links if 'doi.org/'in u]
            row=dict(pi=name,year=year,title=title,paper_url=(dois or links)[0],all_urls=links,citation=citation,
                     source_url=source['final_url'],source_sha256=sha,status='faculty_owned_bibliography_candidate')
            if re.search(r'\[(?:Diploma|Master|Bachelor|Doctoral|Ph\.?D|Dissertation)',citation,re.I):
                row['status']='supervised_thesis_or_dissertation_source_record'
                nonpapers.append(row)
                continue
            rows.append(row)
            n+=1
    summary.append(dict(pi=name,profile_url=profile,source=source,own_heading=own_heading,papers=n,
                        status='owned_publication_list'if section else'owned_profile_without_publication_list'if own_heading else'shared_group_source',
                        source_links=profile_links,all_year_counts=dict(all_years)))
with gzip.open(out/'owned-profile-originals.jsonl.gz','wt')as stream:
    import base64
    for sha,raw in sources.items():stream.write(json.dumps(dict(sha256=sha,raw_base64=base64.b64encode(raw).decode()))+'\n')
with(out/'owned-publications.csv').open('w',newline='')as stream:
    fields=['pi','year','title','paper_url','all_urls','citation','source_url','source_sha256','status']
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for row in rows:writer.writerow({k:json.dumps(v,ensure_ascii=False)if isinstance(v,list)else v for k,v in row.items()})
with(out/'owned-source-nonpapers.csv').open('w',newline='')as stream:
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for row in nonpapers:writer.writerow({k:json.dumps(v,ensure_ascii=False)if isinstance(v,list)else v for k,v in row.items()})
(out/'owned-profile-inventory.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(labs=len(summary),statuses=dict(collections.Counter(r['status']for r in summary)),paper_entries=len(rows),labs_with_papers=len({r['pi']for r in rows}))),flush=True)

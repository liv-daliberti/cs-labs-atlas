"""Apply reviewed explicit appointments and individually dated original rosters."""
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P
import listing_formats as L
import school_web as W
from oa_identity_candidates import name_match

OUT=Path(os.environ['NW_REPORT'])
REVIEWER='codex-nw-second-20261207'

def main():
    pages=[dict(pi=r['pi'],**p) for r in map(json.loads,(OUT/'history-results.jsonl').read_text().splitlines()) for p in r['pages'] if p.get('status')==200 and p.get('text')]
    caches=[sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)]
    live=[sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) for p in [P.data('school-captures.sqlite','northwestern'),OUT.parent/'northwestern-20261206/primary-captures.sqlite']]
    archives=sqlite3.connect(P.data('school-captures.sqlite','northwestern').as_uri()+'?mode=ro',uri=True)
    raws={}
    def original(sha,url=None):
        if sha in raws:return zlib.compress(raws[sha])
        for con in caches:
            if row:=con.execute('select body from pages where sha256=? and status=200',(sha,)).fetchone():break
        else:
            row=None
            for con in live:
                if row:=con.execute('select raw_zlib from live where sha256=? and status=200',(sha,)).fetchone():break
        if not row and url:row=archives.execute('select raw_zlib from captures where capture_url=? and http_status=200',(url,)).fetchone()
        assert row,('Missing original',sha,url)
        b=zlib.decompress(row[0]);assert hashlib.sha256(b).hexdigest()==sha
        raws[sha]=b
        return row[0]
    path=P.reviewed_path('census-overrides-school.json','northwestern',code=OUT.parents[2]);ov=json.loads(path.read_text());periods=[];rosters=[]
    decisions=json.loads((OUT/'history-decisions.json').read_text())
    for name,d in decisions.items():
        found=[(p,m.group()) for p in pages if p['pi']==name and d['url_contains'] in p['url'] and (m:=re.search(d['quote_rx'],p['text'],re.I))]
        assert found,('Selected appointment passage missing',name)
        p,quote=found[-1];original(p['sha256'])
        ev=dict(url=p['url'],sha256=p['sha256'],quote=quote,observed=p['at'],kind='faculty_start',reviewed_by=REVIEWER,reviewed_on='2026-12-06')
        q=dict(start=d['start'],end=d.get('end'),evidence=[ev],reviewed=REVIEWER+' explicit primary faculty chronology',why='Literal named regular faculty appointment chronology in owned CV/biography; no dates inferred from degrees, papers, awards or grants. Current faculty corroboration remains separate; explicit former appointments stay closed.')
        old=ov.setdefault(name,{}).setdefault('periods',[])
        if not any(x.get('start')==q['start'] and x.get('end')==q['end'] for x in old):old.append(q)
        periods.append(dict(pi=name,**q))
    pis=json.loads(P.data('pis.json','northwestern').read_text())
    sources=json.loads((OUT/'roster-history-proposals.json').read_text())['sources']
    if (OUT/'prior-roster-proposals.json').exists():sources+=json.loads((OUT/'prior-roster-proposals.json').read_text())['sources']
    for s in sources:
        if s['status']!=200:continue
        raw=original(s['sha256'],s['url']);html=W.body(raw).decode('utf8','replace');soup=BeautifulSoup(html,'html.parser')
        # Historical IEMS wrapped the literal title paragraph in an xsl-if.
        # Historical Statistics put name and rank in one directory heading.
        if s['department'] in ['IEMS','CS','EECS'] and not s.get('parsed_rows'):
            rows=[]
            for card in soup.select('div.faculty-info'):
                head=card.find('h3')
                if not head:continue
                name=' '.join(head.get_text(' ',strip=True).split());titles=[' '.join(x.get_text(' ',strip=True).split()) for x in card.find_all('p') if not x.select_one('a[href^="mailto:"]')]
                rows.append(dict(name_listed=name,titles=titles,quote_parts=[name]+titles))
        elif s['department']=='STAT' and s.get('parsed_rows')==0:
            rows=[]
            for card in soup.select('div.directory'):
                head=card.find('h3');link=head.find('a') if head else None
                if not link:continue
                name=' '.join(link.get_text(' ',strip=True).split());full=' '.join(head.get_text(' ',strip=True).split());rank=full[len(name):].strip(' |')
                rows.append(dict(name_listed=name,titles=[rank],quote_parts=[full]))
        else:rows=L.FORMATS[s['format']][0](html)
        matches=[]
        for f in rows:
            ranks=[t for t in f['titles'] if re.search('professor|lecturer',t,re.I) and not re.search(r'emerit|adjunct|visiting|research\s+(?:assistant|associate|professor)|teaching|instruction|courtesy|beginning|effective|will join',t,re.I)]
            if not ranks:continue
            targets=[p for p in pis if any(name_match(n,f['name_listed'],strict=True) for n in p['names']+[p['pi']])]
            if len(targets)!=1:continue
            name=targets[0]['pi'];quote=' '.join(f['quote_parts'])
            # Every name and title fragment is in the original visible DOM.
            for part in f['quote_parts']:assert part in ' '.join(soup.get_text(' ',strip=True).split()),(name,part)
            proof=dict(url=s['url'],sha256=s['sha256'],quote=quote,observed=str(s['year']),rank=ranks[0],kind='archived_official_named_faculty_roster',reviewed_by=REVIEWER,reviewed_on='2026-12-06')
            old=ov.setdefault(name,{}).setdefault('year_proofs',[])
            if not any(x.get('sha256')==proof['sha256'] and x.get('quote')==quote for x in old):old.append(proof)
            rosters.append(dict(pi=name,year=s['year'],department=s['department'],source=proof));matches.append(dict(pi=name,quote=quote,rank=ranks[0]))
        s['reviewed_rows']=len(rows);s['reviewed_matches']=matches
    path.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n')
    (OUT/'faculty-history-review.json').write_text(json.dumps(dict(periods=periods,dated_roster_proofs=rosters,dated_person_proofs=[]),indent=2,ensure_ascii=False)+'\n')
    (OUT/'roster-history-review.json').write_text(json.dumps(sources,indent=1,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'historical-primary-sources.jsonl.gz','wt') as f:
        for sha,b in sorted(raws.items()):f.write(json.dumps(dict(sha256=sha,raw_base64=base64.b64encode(b).decode()))+'\n')
    print('Source-verified explicit histories',len(periods),'dated roster proofs',len(rosters),'PIs',len({r['pi'] for r in rosters}))

if __name__=='__main__':main()

"""Add only individually dated, original-byte-verified named professor observations."""
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
import school_web as W

OUT=Path(os.environ['NW_REPORT'])
REVIEWER='codex-nw-second-20261207'
PATTERNS={
 'Daniel Kim':r'Daniel Kim(?:, PhD)? (?:Knight Family Professor of Cardiac Imaging )?(?:Associate Professor of Radiology|Professor of Radiology(?: \(Basic and Translational Radiology Research\))?(?: and McCormick School of Engineering)?|Professor, Radiology \(Basic and Translational Radiology Research\)(?: Professor, McCormick School of Engineering)?)',
 'David M. Liebovitz':r'David M\.? Liebovitz(?:, MD)?(?:(?!Edit My Profile|Education).){0,600}?(?:Associate Professor of Medicine|Professor of Medicine|Professor, Medicine \(General Internal Medicine\))',
 'Lance J. Rips':r'Lance Rips Professor(?= |$)',
}

def main():
    con=sqlite3.connect(P.data('school-captures.sqlite','northwestern').as_uri()+'?mode=ro',uri=True)
    d=json.loads((OUT/'unlisted-history-proposals.json').read_text());accepted=[];held=[];raws={}
    if (OUT/'historical-primary-sources.jsonl.gz').exists():
        for line in gzip.open(OUT/'historical-primary-sources.jsonl.gz','rt'):
            r=json.loads(line);raws[r['sha256']]=base64.b64decode(r['raw_base64'])
    path=P.reviewed_path('census-overrides-school.json','northwestern',code=OUT.parents[2]);ov=json.loads(path.read_text())
    candidates=d['sources']
    pages=[dict(pi=r['pi'],**p) for r in map(json.loads,(OUT/'history-results.jsonl').read_text().splitlines()) for p in r['pages'] if p.get('status')==200 and p.get('text') and r['pi'] in ['David M. Liebovitz','Lance J. Rips'] and 'faculty' in p['url']]
    for p in {p['pi']:p for p in pages if p['url'].startswith('https://')}.values():
        # The own official profile is a 2026 point observation only.
        p=dict(p,year=int(p['at'][:4]),current=True);assert p['year']==2026;candidates.append(p)
    for s in candidates:
        if s['status']!=200:held.append(dict(pi=s['pi'],year=s['year'],reason='unreadable_source'));continue
        text=' '.join(s['text'].split());m=re.search(PATTERNS[s['pi']],text,re.I)
        if not m or re.search(r'Adjunct|Emerit|Visiting|Research Professor|Professor of Instruction',m.group(),re.I):
            held.append(dict(pi=s['pi'],year=s['year'],reason='no_literal_regular_professor_passage'));continue
        if s.get('current'):
            row=con.execute('select raw_zlib from live where url=? and sha256=? and status=200',(s['url'],s['sha256'])).fetchone()
            if not row:
                old=sqlite3.connect((OUT.parent/'northwestern-20261206/primary-captures.sqlite').as_uri()+'?mode=ro',uri=True)
                row=old.execute('select raw_zlib from live where url=? and sha256=? and status=200',(s['url'],s['sha256'])).fetchone()
        else:row=con.execute('select raw_zlib from captures where capture_url=? and sha256=? and http_status=200',(s['url'],s['sha256'])).fetchone()
        assert row,('Original missing',s['url'])
        raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).hexdigest()==s['sha256']
        visible=W.flat(W.extract.blocks(W.body(row[0]),'text/html',s['url']))
        assert m.group() in ' '.join(visible.split()),('Original visible passage missing',s['pi'],s['year'])
        raws[s['sha256']]=raw
        proof=dict(url=s['url'],sha256=s['sha256'],quote=m.group(),observed=str(s['year']),kind='official_named_professor_point_observation',reviewed_by=REVIEWER,reviewed_on='2026-12-06')
        old=ov.setdefault(s['pi'],{}).setdefault('year_proofs',[])
        if not any(q.get('sha256')==proof['sha256'] and q.get('quote')==proof['quote'] for q in old):old.append(proof)
        accepted.append(dict(pi=s['pi'],year=s['year'],source=proof))
    path.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n')
    review=json.loads((OUT/'faculty-history-review.json').read_text());review['dated_person_proofs']=accepted;(OUT/'faculty-history-review.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n')
    (OUT/'unlisted-history-review.json').write_text(json.dumps(dict(accepted=accepted,held=held,errors=d['errors']),indent=2,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'historical-primary-sources.jsonl.gz','wt') as f:
        for sha,raw in sorted(raws.items()):f.write(json.dumps(dict(sha256=sha,raw_base64=base64.b64encode(raw).decode()))+'\n')
    print('Named regular professor point observations',len(accepted),'held',len(held))

if __name__=='__main__':main()

"""Bounded dated-homepage recovery for the remaining largest historical gaps."""
import collections
import csv
import json
import os
import re
import zlib
from pathlib import Path

import atlas_paths as P
import school_web as W
from oa_identity_candidates import toks

OUT=Path(os.environ['TAU_REPORT'])


def main():
    private=Path(os.environ['TAU_PRIVATE_ROOT']);assert P.data('school-captures.sqlite','tau').is_relative_to(private)
    con=W.con('tau');done=set(json.loads((OUT/'history-decisions.json').read_text()));latest={}
    for line in (OUT/'history-results.jsonl').read_text().splitlines():
        try:r=json.loads(line);latest[r['pi']]=r
        except json.JSONDecodeError:pass
    counts=collections.Counter(r['pi'] for r in csv.DictReader((OUT/'papers.csv').open()) if r['affiliation_status']=='tau_authorship' and int(r['year'])<2026)
    results=[]
    for name,count in [(n,c) for n,c in counts.most_common() if n not in done][:30]:
        pages=latest.get(name,{}).get('pages',[])
        urls=[p['url'] for p in pages if p.get('status')==200 and not any(x in p['url'] for x in ['staff_faculty','our-researchers','Engineering-Faculty','/Our-Team','/profile/','/publications','/papers/']) and 'pdf' not in p['url'].lower()]
        if not urls:urls=[p['url'] for p in pages if '/profile/' in p['url'] and p.get('status')==200]
        urls=list(dict.fromkeys(re.sub('^https?://','',u).rstrip('/') for u in urls))[:1]
        result=dict(pi=name,historical_leads=count,queried_urls=urls,captures=[],errors=[])
        for url in urls:
            print('PERSON INDEX',name,url,flush=True)
            try:rows=W.cdx_rows(con,url,frm='2016',to='2025',collapse='timestamp:4')
            except RuntimeError as exc:result['errors'].append(str(exc));continue
            if not rows:continue
            row=min(rows,key=lambda r:r['timestamp'])
            try:cap,status,sha,blocks=W.capture(con,row['timestamp'],row['original'],url,'dated-person:'+name)
            except RuntimeError as exc:result['errors'].append(str(exc));continue
            source=dict(url=cap,status=status,sha256=sha,year=int(row['timestamp'][:4]))
            if status==200:
                source['text']=' '.join(t for _,t in blocks)
                source['identity_tokens_present']=all(t in source['text'].lower() for t in [toks(name)[0],toks(name)[-1]])
                source['faculty_role_in_opening']=bool(re.search(r'\bprofessor|faculty member|senior lecturer|associate prof|assistant prof',source['text'][:2200],re.I))
                source['school_in_opening']=bool(re.search(r'tel[ -]aviv|tau\.ac\.il',source['text'][:2200],re.I))
            result['captures'].append(source)
        results.append(result)
        (OUT/'person-history-proposals.json').write_text(json.dumps(dict(results=results),indent=1,ensure_ascii=False)+'\n')
        print('PERSON CAPTURE',name,[(s['year'],s['status'],s.get('faculty_role_in_opening')) for s in result['captures']],flush=True)
    (OUT/'person-history-proposals.json').write_text(json.dumps(dict(results=results),indent=1,ensure_ascii=False)+'\n')


if __name__=='__main__':main()

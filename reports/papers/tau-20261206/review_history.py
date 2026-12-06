"""Apply individually reviewed, hash-verified faculty histories and dated rosters."""
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from pihier.periods import contains

OUT=Path(os.environ.get('TAU_REPORT') or Path(__file__).resolve().parent)


def read(path):return json.loads(Path(path).read_text())


def main():
    selections=read(OUT/'history-decisions.json');pages=[]
    for name in ['history-cached-results.jsonl','history-results.jsonl','history-followed-results.jsonl','history-extra-results.jsonl']:
        if not (OUT/name).exists():continue
        for line in (OUT/name).read_text().splitlines():
            try:r=json.loads(line)
            except json.JSONDecodeError:continue
            for p in r.get('pages',[r]):
                if p.get('text'):pages.append(dict(p,pi=r['pi']))
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    canonical=sqlite3.connect(P.data('school-captures.sqlite','tau').as_uri()+'?mode=ro',uri=True)
    def body(sha):
        r=cache.execute('select body from pages where sha256=? and status=200',(sha,)).fetchone()
        if not r:r=canonical.execute('select raw_zlib from live where sha256=? and status=200',(sha,)).fetchone()
        assert r,sha
        b=zlib.decompress(r[0]);assert hashlib.sha256(b).hexdigest()==sha
        return b
    norm=lambda url:re.sub(r'^https?://','',url).split('#')[0].rstrip('/')
    checked=[];missing=[]
    for name,d in selections.items():
        found=[]
        for p in pages:
            if p['pi']!=name or norm(p['url'])!=norm(d['url']):continue
            match=re.search(d['quote_rx'],p['text'],re.I)
            if match:found.append((p,match.group()))
        if not found:
            missing.append(name);continue
        p,quote=found[-1];body(p['sha256'])
        checked.append(dict(pi=name,start=d['start'],end=d.get('end'),evidence=dict(url=p['url'],sha256=p['sha256'],quote=quote,
                       observed=p.get('at') or p.get('observedAt'),kind='faculty_start',reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')))
    assert not missing,('Selected passages must be found exactly in their retained primary source',missing)
    path=P.reviewed_path('census-overrides-school.json','tau',code=OUT.parents[2]);overrides=read(path)
    for c in checked:
        evidence=[c['evidence']]
        if c.get('end'):
            evidence.append(dict(c['evidence'],kind='faculty_end_moved'))
        q=dict(start=c['start'],end=c.get('end'),evidence=evidence,
               reviewed='codex-tau-papers-20261206 primary faculty chronology',
               why='Individually reviewed owned biography/CV chronology; keep source year/month precision. Consecutive faculty-rank promotions are the same institutional appointment. Current faculty evidence is retained separately; no appointment dates inferred from publication years.')
        target=overrides.setdefault(c['pi'],{});periods=target.setdefault('periods',[])
        if not any(p.get('start')==q['start'] and p.get('end')==q['end'] for p in periods):periods.append(q)
        if 'unproven_years' in target:
            target['unproven_years']=[y for y in target['unproven_years'] if contains(q['start'],q['end'],str(y),asof='2026-12-06')!='supported']
    roster_review=[]
    proposals=OUT/'roster-history-proposals.json'
    if proposals.exists():
        raw=P.data('school-captures.sqlite','tau')
        private=Path(os.environ['TAU_PRIVATE_ROOT'])
        env=dict(os.environ,CS_ATLAS_CODE=str(private),CS_ATLAS_HIERARCHY=str(private/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(private/'school-data'),CS_ATLAS_LISTINGS=str(private/'listings'))
        import subprocess
        query='import atlas_paths as P;print(P.data("school-captures.sqlite","tau"))'
        raw=Path(subprocess.check_output([str(P.PY),'-c',query],env=env,text=True).strip())
        assert raw.is_relative_to(private)
        archives=sqlite3.connect(raw.as_uri()+'?mode=ro',uri=True)
        for s in read(proposals)['sources']:
            if s['status']!=200:continue
            original=archives.execute('select raw_zlib from captures where capture_url=?',(s['url'],)).fetchone()
            assert original and hashlib.sha256(zlib.decompress(original[0])).hexdigest()==s['sha256']
            for m in s['matches']:
                proof=dict(url=s['url'],sha256=s['sha256'],quote=m['quote'],observed=str(s['year']),rank='Prof.',
                           kind='stored_official_faculty_roster:'+s['department'],reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')
                existing=overrides.setdefault(m['pi'],{}).setdefault('year_proofs',[])
                if not any(p.get('sha256')==proof['sha256'] and p.get('quote')==proof['quote'] for p in existing):existing.append(proof)
                roster_review.append(dict(pi=m['pi'],year=s['year'],source=proof))
    path.write_text(json.dumps(overrides,indent=1,ensure_ascii=False)+'\n')
    (OUT/'faculty-history-review.json').write_text(json.dumps(dict(periods=checked,dated_roster_proofs=roster_review),indent=2,ensure_ascii=False)+'\n')
    print('Source-verified periods',len(checked),'dated roster proofs',len(roster_review))


if __name__=='__main__':main()

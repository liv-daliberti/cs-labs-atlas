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
    person_review=[]
    if (OUT/'person-history-decisions.json').exists():
        decisions=read(OUT/'person-history-decisions.json')
        proposals=read(OUT/'person-history-proposals.json')
        for result in proposals['results']:
            for source in result['captures']:
                if result['pi'] not in decisions:continue
                match=re.search(decisions[result['pi']],source.get('text',''),re.I)
                assert match,('Reviewed named faculty quote missing',result['pi'])
                proof=dict(url=source['url'],sha256=source['sha256'],quote=match.group(),observed=str(source['year']),
                           kind='archived_named_faculty_homepage',reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')
                original=archives.execute('select raw_zlib from captures where capture_url=?',(source['url'],)).fetchone()
                assert original and hashlib.sha256(zlib.decompress(original[0])).hexdigest()==proof['sha256']
                existing=overrides.setdefault(result['pi'],{}).setdefault('year_proofs',[])
                if not any(p.get('sha256')==proof['sha256'] and p.get('quote')==proof['quote'] for p in existing):existing.append(proof)
                person_review.append(dict(pi=result['pi'],year=source['year'],source=proof))
        # The archived 2019 Sivan Toledo profile also retains a literal, named
        # Faculty Members > School of Computer Science navigation list.
        from oa_identity_candidates import name_match
        pis=read(P.data('pis.json','tau'))
        page=next(s for r in proposals['results'] if r['pi']=='Sivan Toledo' for s in r['captures'] if s['status']==200)
        block=page['text'].split('Faculty Members School of Chemistry School of Computer Science ',1)[1].split('School of Mathematical Sciences',1)[0]
        # These six Dr.-titled people are explicitly inside the Faculty Members
        # list, not a general directory. They are already accepted native PIs.
        prefix='Faculty Members School of Chemistry School of Computer Science '+block.split('Prof.',1)[0].strip()
        for literal in re.findall(r'Dr\. (.*?)(?= Dr\.|$)',block.split('Prof.',1)[0].strip()):
            targets=[p for p in pis if any(name_match(n,literal,strict=True) for n in p['names']+[p['pi']])]
            if len(targets)!=1:continue
            assert prefix in page['text']
            proof=dict(url=page['url'],sha256=page['sha256'],quote=prefix,observed=str(page['year']),rank='Dr. (explicit faculty membership)',
                       kind='archived_official_named_faculty_navigation',reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')
            original=archives.execute('select raw_zlib from captures where capture_url=?',(page['url'],)).fetchone()
            assert hashlib.sha256(zlib.decompress(original[0])).hexdigest()==proof['sha256']
            existing=overrides.setdefault(targets[0]['pi'],{}).setdefault('year_proofs',[])
            if not any(p.get('sha256')==proof['sha256'] and p.get('quote')==proof['quote'] for p in existing):existing.append(proof)
            person_review.append(dict(pi=targets[0]['pi'],year=page['year'],source=proof))
        for literal in re.findall(r'Prof\. (.*?)(?= Prof\.|$)',block):
            targets=[p for p in pis if any(name_match(n,literal,strict=True) for n in p['names']+[p['pi']])]
            if len(targets)!=1:continue
            proof=dict(url=page['url'],sha256=page['sha256'],quote='Prof. '+literal,observed=str(page['year']),rank='Prof.',
                       kind='archived_official_named_faculty_navigation',reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')
            original=archives.execute('select raw_zlib from captures where capture_url=?',(page['url'],)).fetchone()
            assert hashlib.sha256(zlib.decompress(original[0])).hexdigest()==proof['sha256']
            existing=overrides.setdefault(targets[0]['pi'],{}).setdefault('year_proofs',[])
            if not any(p.get('sha256')==proof['sha256'] and p.get('quote')==proof['quote'] for p in existing):existing.append(proof)
            person_review.append(dict(pi=targets[0]['pi'],year=page['year'],source=proof))
    bio=next(p for p in pages if p['pi']=='Michael Margaliot' and p['url']=='https://sontaglab.org/FTPDIR/margaliot_sontag_tuller_automatica2016.pdf')
    match=re.search(r'Michael Margaliot received his Ph.D..{0,400}He is currently a Professor and Chair of this department\.',bio['text'])
    assert match and 'Automatica 67 (2016)' in bio['text'][:3000]
    body(bio['sha256'])
    proof=dict(url=bio['url'],sha256=bio['sha256'],quote='Automatica 67 (2016) 178–184; '+match.group(),observed='2016',rank='Professor',
               kind='dated_primary_author_biography',reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06')
    existing=overrides.setdefault('Michael Margaliot',{}).setdefault('year_proofs',[])
    if not any(p.get('sha256')==proof['sha256'] and p.get('quote')==proof['quote'] for p in existing):existing.append(proof)
    person_review.append(dict(pi='Michael Margaliot',year=2016,source=proof))
    path.write_text(json.dumps(overrides,indent=1,ensure_ascii=False)+'\n')
    (OUT/'faculty-history-review.json').write_text(json.dumps(dict(periods=checked,dated_roster_proofs=roster_review,dated_person_proofs=person_review),indent=2,ensure_ascii=False)+'\n')
    print('Source-verified periods',len(checked),'dated roster proofs',len(roster_review),'dated person proofs',len(person_review))


if __name__=='__main__':main()

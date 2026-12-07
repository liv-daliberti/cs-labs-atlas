"""Apply individually selected faculty chronology, verifying original body hashes."""
import base64,gzip,hashlib,json,os,re,sqlite3,zlib
from pathlib import Path
import atlas_paths as P
OUT=Path(os.environ['STONYBROOK_REPORT'])
def main():
    pages=[]
    for fn in ['history-results.jsonl']:
        for line in (OUT/fn).read_text().splitlines():
            r=json.loads(line)
            for p in r['pages']:
                if p.get('status')==200 and p.get('text'):pages.append(dict(pi=r['pi'],**p))
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    original=sqlite3.connect(P.data('school-captures.sqlite','stonybrook').as_uri()+'?mode=ro',uri=True)
    def body(sha):
        row=cache.execute('select body from pages where sha256=? and status=200',(sha,)).fetchone()
        if not row:row=original.execute('select raw_zlib from live where sha256=? and status=200',(sha,)).fetchone()
        assert row,('Original source missing',sha)
        b=zlib.decompress(row[0]);assert hashlib.sha256(b).hexdigest()==sha
        return b
    decisions=json.loads((OUT/'history-decisions.json').read_text());checked=[];raws={}
    for d in decisions:
        name=d['pi']
        found=[(p,m.group()) for p in pages if p['pi']==name and p['url']==d['url'] and (m:=re.search(d['quote_rx'],p['text'],re.I))]
        assert found,('Exact selected appointment passage missing',name)
        p,quote=found[-1];raws[p['sha256']]=body(p['sha256'])
        checked.append(dict(pi=name,start=d['start'],end=d.get('end'),asof=d.get('asof') or p['at'][:10],evidence=dict(url=p['url'],sha256=p['sha256'],quote=quote,observed=p['at'],
            kind='faculty_start',reviewed_by='codex-stonybrook-papers-20261207',reviewed_on='2026-12-07')))
    path=P.reviewed_path('census-overrides-school.json','stonybrook',code=OUT.parents[2]);overrides=json.loads(path.read_text())
    for c in checked:
        target=overrides.setdefault(c['pi'],{});periods=target.setdefault('periods',[])
        q=dict(start=c['start'],end=c['end'],asof=c['asof'],evidence=[c['evidence']],reviewed='codex-stonybrook-papers-20261207 explicit primary faculty chronology',
            why='Exact named faculty appointment chronology in owned biography/CV; current faculty corroboration retained separately. No dates inferred from publications, degrees, grants or awards. Source precision preserved.')
        if not any(p.get('start')==q['start'] and p.get('end')==q['end'] for p in periods):periods.append(q)
    # Individually reviewed, explicit successive ranks on a single owned CV
    # establish faculty service across promotion boundaries. These are not
    # inferred bridges between undated rosters or separate employers.
    continuous=[]
    names={d['pi'] for d in decisions if d.get('continuous_faculty_chronology')}
    for name in sorted(names):
        ranks=sorted((c for c in checked if c['pi']==name),key=lambda c:c['start'])
        assert len(ranks)>1 and ranks[-1]['end'] is None
        assert len({(c['evidence']['url'],c['evidence']['sha256']) for c in ranks})==1
        span=dict(start=ranks[0]['start'],end=None,asof=ranks[-1]['asof'],evidence=[c['evidence'] for c in ranks],
                  reviewed='codex-stonybrook-papers-20261207 explicit continuous primary faculty chronology',
                  why='The single owned CV explicitly lists successive Stony Brook faculty ranks. Their boundaries are rank promotions within continuous faculty service, not school departures. Aggregate the stated service span while retaining first-start precision and every original rank passage; no roster continuity or publication-date inference.')
        periods=overrides.setdefault(name,{}).setdefault('periods',[])
        if not any(p.get('start')==span['start'] and p.get('end') is None for p in periods):periods.append(span)
        continuous.append(dict(pi=name,**span))
    path.write_text(json.dumps(overrides,indent=1,ensure_ascii=False)+'\n')
    doc=dict(periods=checked,continuous_faculty_chronologies=continuous,dated_roster_proofs=[],dated_person_proofs=[])
    (OUT/'faculty-history-review.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'historical-primary-sources.jsonl.gz','wt') as f:
        for sha,b in sorted(raws.items()):f.write(json.dumps(dict(sha256=sha,proofs=[dict(pi=r['pi'],**r['evidence']) for r in checked if r['evidence']['sha256']==sha],raw_base64=base64.b64encode(b).decode()))+'\n')
    print('Source-verified explicit faculty histories',len(checked))
if __name__=='__main__':main()

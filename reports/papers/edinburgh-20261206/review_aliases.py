"""Record reviewed public publication-name variants with retained source evidence."""
import gzip,hashlib,json,os,sqlite3,zlib
from pathlib import Path
from cs_related_candidates import school_test
OUT=Path(os.environ['EDINBURGH_REPORT'])
def main():
    aliases=json.loads((OUT/'name-aliases.json').read_text());decisions=json.loads((OUT/'review-decisions.json').read_text())
    proposals=json.loads((OUT/'identity-proposals.json').read_text());at_school=school_test('edinburgh')
    accepted={n:v['openalex'] for n,v in proposals['auto'].items() if n not in decisions['held']}
    accepted.update({n:['https://openalex.org/'+a if not a.startswith('https://') else a for a in ids] for n,ids in decisions['accepted'].items()})
    page_urls={
        'Andrea Weisse':'https://biomedicalcomputationgroup.github.io/people/andreaWeisse/',
        'Alexandra Birch-Mayne':'https://sites.google.com/view/alexandra-birch/',
        'Don Sannella':'https://homepages.inf.ed.ac.uk/dts/pub/SannellaDT.html',
        'Ram Ramamoorthy':'https://homepages.inf.ed.ac.uk/sramamoo/rad-people.html',
        'Tj Elmas':'https://tugrulcan.com/cv.html',
        'Zee Talat':'https://www.responsiblenlp.org/supervisor-zee-talat/',
        'Bob Fisher':'https://homepages.inf.ed.ac.uk/rbf/',
        'Marc Juarez Miro':'https://mjuarezm.github.io/',
        'Raul Garcia-Patron Sanchez':'https://www.quantumsoftwarelab.com/qsl-board/raul-garcia-patron-sanchez',
        'Nicholas Polydorides':'https://npolydorides.github.io/',
        'Alexantrou Serb':'https://eng.ed.ac.uk/spads-cdt/about/our-people/leadership-team'}
    pages=[]
    for l in (OUT/'history-extra-results.jsonl').read_text().splitlines():
        r=json.loads(l)
        pages.extend(dict(pi=r['pi'],**p) for p in r['pages'] if p.get('status')==200 and p.get('text'))
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    evidence={n:list(v.get('evidence',[])) for n,v in aliases.items()}
    for n,url in page_urls.items():
        matches=[p for p in pages if p['pi']==n and p['url']==url]
        assert matches,('Owned source unavailable',n,url)
        p=matches[-1];raw=cache.execute('select body from pages where sha256=? and status=200',(p['sha256'],)).fetchone()
        assert raw and hashlib.sha256(zlib.decompress(raw[0])).hexdigest()==p['sha256']
        positions=[p['text'].find(a) for a in [n]+aliases[n]['aliases'] if a in p['text']]
        start=max(0,min(positions)-50) if positions else 0
        evidence[n].append(dict(url=url,sha256=p['sha256'],quote=p['text'][start:start+550],source='retained owned homepage / bibliography',observed=p['at']))
    # Bjoern/Björn is an orthographic variant; Bea/Beatrice and Kia/Kianoush
    # were individually reviewed against their native discipline and full raw
    # institutional bylines. This is publication identity, never a date proof.
    by_aid={a:n for n in aliases for a in accepted.get(n,[])}
    with gzip.open(OUT/'openalex-source-works.jsonl.gz','rt') as f:
        for l in f:
            w=json.loads(l)
            for a in w.get('authorships',[]):
                n=by_aid.get((a.get('author') or {}).get('id'))
                if not n or not at_school(a) or any(e.get('source')=='retained institutional raw authorship' for e in evidence[n]):continue
                evidence[n].append(dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),
                    sha256=hashlib.sha256(json.dumps(w,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
                    quote=(a.get('raw_author_name') or '')+' | '+'; '.join(a.get('raw_affiliation_strings') or []),
                    source='retained institutional raw authorship',author_id=(a.get('author') or {}).get('id'),observed=w.get('publication_date')))
    for n,v in aliases.items():
        assert evidence[n],('No retained publication identity source',n)
        if n in ['Bjoern Franke','Bea Alex','Kia Nazarpour']:assert any(e['source']=='retained institutional raw authorship' for e in evidence[n]),n
        evidence[n]=list({(e.get('url'),e.get('sha256'),e.get('quote')):e for e in evidence[n]}.values())
        v.update(review_status='reviewed_publication_name',evidence=evidence[n],reviewed_by='codex-edinburgh-papers-20261206',
            why='Individually reviewed professional publication-name form, source-owned homepage/bibliography or original named institutional authorship, full byline and subject context. No appointment dates or personal attributes inferred.')
    (OUT/'name-aliases.json').write_text(json.dumps(aliases,indent=2,ensure_ascii=False)+'\n')
    print('Reviewed publication-name variants',len(aliases))
if __name__=='__main__':main()

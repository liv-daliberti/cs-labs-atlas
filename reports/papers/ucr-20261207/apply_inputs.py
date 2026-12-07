"""Apply reviewed UCR author and annual faculty evidence, preserving source precision."""
import base64
import collections
import gzip
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path
from urllib.parse import quote

import atlas_paths as P
from cs_related_candidates import school_test
from pihier.common import ndoi, norm_title, work_sha
from pihier.names import Name

OUT = Path(os.environ['UCR_REPORT'])
SESSION = 'codex-ucr-papers-20261207'


def read(path):
    path=Path(path)
    return json.load(gzip.open(path,'rt')) if path.suffix=='.gz' else json.loads(path.read_text())


def main():
    pis=read(OUT/'native-before/pis.json')
    assert len(pis)==90
    decisions=read(OUT/'review-decisions.json')['decisions']
    people=read(OUT/'dblp-persons.json.gz')['persons']
    xml=read(OUT/'integration-dblp-xml.json.gz')['profiles']
    recent=read(OUT/'owned-doi-identity-records.json.gz')
    sources=read(OUT/'takeover-sources.json')
    history=[json.loads(line)for line in (OUT/'history-results.jsonl').read_text().splitlines()]
    sources += [dict(pi=r['pi'],**page)for r in history for page in r['pages'] if page.get('status')==200]
    originals={}
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)

    def primary(pi,url,pattern):
        r=next(s for s in sources if s['url']==url and s.get('status')==200)
        text=' '.join((r.get('text')or'').split())
        match=re.search(pattern,text,re.I)
        assert match,('Literal primary passage missing',pi,url,pattern)
        raw=base64.b64decode(r['raw_base64']) if r.get('raw_base64') else None
        if raw is None:
            row=cache.execute('select body from pages where sha256=? and status=200',(r['sha256'],)).fetchone()
            assert row,('Original bytes missing',url)
            raw=zlib.decompress(row[0])
        assert hashlib.sha256(raw).hexdigest()==r['sha256']
        originals[r['sha256']]=dict(url=url,sha256=r['sha256'],raw_base64=base64.b64encode(raw).decode())
        return dict(url=url,sha256=r['sha256'],quote=match.group(),reviewed_by=SESSION,reviewed_on='2026-12-07')

    overrides_path=P.reviewed_path('census-overrides-school.json','ucr',code=OUT.parents[2])
    overrides=read(overrides_path)
    cats=read(OUT/'catalogue-faculty-candidates.json')
    selected={}
    for row in cats:
        if not row['held']:
            selected.setdefault((row['pi'],row['year']),row)
    cat_docs={}
    for year in sorted({r['year']for r in selected.values()}):
        doc=read(OUT/f'catalogue-{year}.json.gz');raw=base64.b64decode(doc['raw_base64'])
        assert hashlib.sha256(raw).hexdigest()==doc['sha256']
        cat_docs[year]=doc
    annual=[]
    for (pi,year),r in sorted(selected.items()):
        assert r['sha256']==cat_docs[year]['sha256']
        proof=dict(url=quote(r['url'],safe=':/?&=%#')+'#page='+str(r['physical_page']),sha256=r['sha256'],quote=r['quote'],
                   observed=str(year),kind='dept_listing:official_UCR_catalogue',rank='ladder',rank_as_listed=r['role'],
                   reviewed_by=SESSION,reviewed_on='2026-12-07',
                   why='Literal named faculty entry and professor role in the registrar-linked catalogue for this exact year. This is a year proof, never inferred continuity.')
        target=overrides.setdefault(pi,{}).setdefault('year_proofs',[])
        if not any(p.get('url')==proof['url'] and p.get('observed')==proof['observed']for p in target):target.append(proof)
        annual.append(dict(pi=pi,**proof))
    manual=[]
    def year_proof(pi,year,url,pattern,why):
        proof=dict(primary(pi,url,pattern),observed=str(year),kind='dept_listing:primary_dated_faculty_role',rank='ladder',why=why)
        target=overrides.setdefault(pi,{}).setdefault('year_proofs',[])
        if not any(p.get('url')==url and p.get('observed')==str(year)for p in target):target.append(proof)
        manual.append(dict(pi=pi,**proof))
    # The CV explicitly bounds the UCR appointment; it now lists Georgia Tech.
    for year in [2024,2025]:
        year_proof('Jiachen Li',year,'https://jiachenli94.github.io/CV_Jiachen_Li.pdf',
                   r'University of California, Riverside Riverside, CA, USA Assistant Professor 2024\s*[–-]\s*2026',
                   'Explicit bounded UCR assistant-professor appointment2024–2026 in the current owned CV. No continuing UCR appointment inferred after the move.')
    year_proof('Neftali Watkinson',2021,'https://insideucr.ucr.edu/stories/2021/12/17/meet-2021-22s-new-faculty-members',
               r'Neftali Watkinson Medina, an assistant professor in the Department of Computer Science',
               'Named new UCR faculty role in the explicitly dated2021university announcement.')
    year_proof('Neftali Watkinson',2024,'https://news.ucr.edu/ucr-magazine/spring-2024/office-hours',
               r'Watkinson, an assistant teaching professor of computer science in UCR.s Marlan and Rosemary Bourns College of Engineering, joined UCR in 2021',
               'Named current role in the Spring2024university magazine; original start year retained as a source statement, not projected beyond its date.')
    orientation='https://engr.ucr.edu/sites/default/files/2025-11/compilation_nfo-2025_10.15.25.pdf'
    year_proof('Weizi Li',2025,orientation,r'Welcome, New Faculty Computer Science & Engineering.{0,400}Weizi Li.{0,400}Professor',
               'Visually verified physical slide3: Weizi Li, Assistant Teaching Professor, in the2025new-faculty orientation; title column checked against retained PDF image.')
    year_proof('Vishwanath Saragadam',2025,'https://raise.ucr.edu/event-list/2025/05/30/ai-seminar-non-linear-signal-processing-implicit-neural-representations',
               r'Vishwanath Saragadam is an Assistant Professor in the Department of Electrical and Computer Engineering \(ECE\) at the University of California Riverside',
               'Explicit named faculty role in the university seminar announcement datedMay30,2025.')
    wantong=primary('Wantong Li','https://wantongli.ucr.edu/',r'Jul, 2024 Wantong Li joins UC Riverside Department of Electrical and Computer Engineering \(ECE\) as a tenure-track Assistant Professor')
    period=dict(start='2024-07',end=None,asof='2026-12-07',evidence=[wantong],reviewed=SESSION,
                why='Explicit July2024faculty arrival and current owned faculty biography. Month precision preserved; no earlier UCR faculty appointment inferred.')
    target=overrides.setdefault('Wantong Li',{}).setdefault('periods',[])
    if period not in target:target.append(period)
    manual.append(dict(pi='Wantong Li',**period))
    # Trusted publication names come from selected, independently correlated profiles.
    alias_primary={'Nael Abu-Ghazaleh':primary('Nael Abu-Ghazaleh','https://www.cs.ucr.edu/~nael/',r'Nael B\. Abu.Ghazaleh'),
                   'Evangelos Christidis':primary('Evangelos Christidis','https://www.cs.ucr.edu/~vagelis/',r'Vagelis Hristidis \(official name: Evangelos Christidis\)'),
                   'M. Salman Asif':primary('M. Salman Asif','http://www.ece.ucr.edu/~sasif',r'Salman Asif M\. Salman Asif Professor')}
    works=[json.loads(line)for line in gzip.open(OUT/'openalex-source-works.jsonl.gz','rt')]
    works += [r['record']for r in recent['records']]
    at_school=school_test('ucr'); by_aid=collections.defaultdict(list)
    for w in works:
        for a in w.get('authorships',[]):
            aid=(a.get('author')or{}).get('id')
            if aid:by_aid[aid].append((w,a))
    bindings={};queries=[];review=[]
    for p in pis:
        pi=p['pi'];d=decisions[pi];pid=d['dblp'];person=people.get(pid,{})
        ids=list(d['accepted_openalex'])
        if pi in recent['leads']:
            assert recent['owned_bibliographies'][pi]['pid']==pid
            ids=list(recent['leads'][pi]);assert ids,('No recovered query identity',pi)
        restricted=list(d['scope_to_owned_bibliography'])
        if pi=='Weizi Li':restricted=list(ids)
        aliases=[re.sub(r'\s+\d{4}$','',n)for n in person.get('names',[])]
        if pi=='Evangelos Christidis':aliases+=['Vagelis Hristidis']
        if pi=='M. Salman Asif':aliases+=['Salman Asif']
        if pi=='Neftali Watkinson':aliases+=['Neftali Watkinson Medina','Neftali W. Medina']
        names=list(dict.fromkeys(p['names']+aliases)); matcher=Name(names)
        ds={ndoi(x)for pub in person.get('pubs',[])for x in pub.get('dois',[])}
        titles={norm_title(pub['title'])for pub in person.get('pubs',[])}
        evidence=[];scopes={};all_orcids=set(person.get('orcid',[]))
        for aid in ids:
            pairs=[(w,a)for w,a in by_aid[aid]if matcher.match(a.get('raw_author_name')or(a.get('author')or{}).get('display_name')or'') and (at_school(a)or pi in recent['leads'] and ndoi(w.get('doi'))in ds)]
            assert pairs,('No compatible original byline for reviewed identity',pi,aid)
            w,a=max(pairs,key=lambda pair:len(pair[1].get('raw_author_name')or''))
            evidence.append(dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=work_sha(w),quote=(a.get('raw_author_name')or'')+' | '+'; '.join(a.get('raw_affiliation_strings')or[]),basis=d['basis']))
            for _,a in pairs:
                if (a.get('author')or{}).get('orcid'):all_orcids.add(a['author']['orcid'].rsplit('/',1)[-1])
            if restricted:
                scoped=aid in restricted
                scopes[aid]=sorted({w['id']for w,a in pairs if not scoped or ndoi(w.get('doi'))in ds or norm_title(w.get('title')or'')in titles})
                assert scopes[aid],('Empty exact-work scope',pi,aid)
        b=dict(openalex=ids,aliases=list(dict.fromkeys(aliases)),openalex_evidence=evidence,reviewed_by=SESSION,reviewed_on='2026-12-07',
               why='Reviewed named UCR author identity only. Faculty appointment, raw school affiliation, publication genre and edition checks remain mandatory.')
        if pid:
            profile=xml[pid];assert hashlib.sha256(profile['body'].encode()).hexdigest()==profile['sha256']
            b.update(dblp=[pid],dblp_evidence=dict(url=pid,dump=P.DBLP_DUMP_XML.name,sha256=profile['sha256'],quote=re.search(r'<author[^>]*>.*?</author>',profile['body'],re.S).group(),basis='Reviewed exact DOI correlation with chartered school bylines, or independently linked and title-correlated owned publication list.'))
            b['orcid']=person.get('orcid',[]) if len(person.get('orcid',[]))==1 else sorted(set(person.get('orcid',[]))&all_orcids)
        if pi in alias_primary:b['publication_name_alias_source']=alias_primary[pi]
        if pi in recent['owned_bibliographies']:b['owned_bibliography_evidence']=recent['owned_bibliographies'][pi]
        if scopes:b.update(openalex_work_scope=scopes,openalex_scope_reason='Conflicting provider ORCIDs or weak split clusters require exact per-work support; global main IDs are explicitly enumerated too.',orcid=[],orcid_drop=sorted(all_orcids))
        bindings[pi]=b
        queries.append(dict(p,names=names,dblp=[pid]if pid else [],reviewedOpenAlex=ids,orcid=b.get('orcid',[]),scope_to_owned_bibliography=restricted,owned_dois=sorted(ds),owned_titles=sorted(titles)))
        review.append(dict(pi=pi,openalex=ids,dblp=pid,scoped_ids=restricted,annual_years=sorted(y for n,y in selected if n==pi)))
    overrides_path.write_text(json.dumps(overrides,indent=1,ensure_ascii=False)+'\n')
    P.reviewed_path('identity-bindings-school.json','ucr',code=OUT.parents[2]).write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n')
    for name,value in [('query-targets.json',queries),('identity-integration-review.json',review),('faculty-date-review.json',dict(annual=annual,primary=manual))]:
        (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'reviewed-primary-originals.json.gz','wt')as f:json.dump(list(originals.values()),f,ensure_ascii=False)
    print('Reviewed90faculty identities;',len(annual),'exact annual proofs;',len(manual),'primary date proofs',flush=True)


if __name__=='__main__':main()

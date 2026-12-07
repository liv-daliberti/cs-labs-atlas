"""Verify owned publication names, a director ORCID, and fragmented author records."""
import base64
import gzip
import hashlib
import html
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from cs_related_candidates import works, school_test
from pihier.common import ndoi

OUT=Path(os.environ['MPG_REPORT'])
REVIEWER='codex-mpg-papers-20261207'
def read(p):return json.loads(Path(p).read_text())
def main():
    histories={r['pi']:r for r in map(json.loads,(OUT/'history-results.jsonl').read_text().splitlines())}
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    school=sqlite3.connect(P.data('school-captures.sqlite','mpg').as_uri()+'?mode=ro',uri=True);raws={}
    def original(page):
        sha=page['sha256'];row=cache.execute('select body from pages where sha256=? and status=200',(sha,)).fetchone()
        if not row:row=school.execute('select raw_zlib from live where sha256=? and status=200',(sha,)).fetchone()
        assert row,sha
        raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).hexdigest()==sha;raws[sha]=raw
    aliases={};xml=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))['profiles']
    for lead in read(OUT/'publication-alias-leads.json'):
        name=lead['pi'];x=xml[lead['dblp']];assert hashlib.sha256(x['body'].encode()).hexdigest()==lead['source']['sha256']
        selected=[a for a in lead['aliases'] if not (name=='Asia J. Biega' and a.startswith('Joanna'))]
        if not selected:continue
        tags=re.findall(r'<author[^>]*>(.*?)</author>',x['body'],re.S)
        assert all(a in [re.sub(r'\s+\d{4}$','',html.unescape(t)) for t in tags] for a in selected)
        aliases[name]=dict(aliases=selected,review_status='reviewed_publication_name',url=lead['dblp'],sha256=x['sha256'],quote=' | '.join(tags),why='Literal author-name forms on the same original official bibliography, independently correlated by DOI/ORCID with the reviewed in-scope author; publication identity only. Aliases of separate source records remain held.')
    d=next(p for p in histories['Danupon Na Nongkai']['pages'] if p.get('status')==200 and '/about' in p['url']);original(d)
    orcid='0000-0003-4468-2675';assert orcid in d['text'] and d['text'].startswith('Danupon Nanongkai')
    aliases['Danupon Na Nongkai']=dict(aliases=['Danupon Nanongkai'],review_status='reviewed_publication_name',url=d['url'],sha256=d['sha256'],quote=d['text'].split(' - ',1)[0],why='The retained own MPI-INF profile links this personal site; the site prints the publication spelling, exact ORCID and explicit MPI-INF directorship.')
    stats=json.load(gzip.open(P.data('oa-author-stats.json.gz','mpg'),'rt'))['authors'];targets=[aid for aid,v in stats.items() if orcid in v.get('orcids',{}) and any('Danupon' in n and 'Nanongkai' in n for n in v.get('raw',{}))];assert targets==['https://openalex.org/A5074369690'],targets
    existing=list(map(json.loads,gzip.open(OUT/'openalex-source-works.jsonl.gz','rt')));known={w['id'] for w in existing};at_school=school_test('mpg');added=[]
    for w in works('mpg'):
        if w['id'] not in known and any((a.get('author') or {}).get('id') in targets and at_school(a) for a in w.get('authorships',[])):added.append(w);known.add(w['id'])
    if added:
        with gzip.open(OUT/'openalex-source-works.jsonl.gz','at') as f:
            for w in added:f.write(json.dumps(w,ensure_ascii=False)+'\n')
    j=next(p for p in histories['Jonas Fischer']['pages'] if p.get('status')==200 and 'people/jonas-fischer' in p['url']);original(j);owned={}
    for m in re.finditer(r'@(article|inproceedings|incollection|book|misc)\{(.*?)\}\s*Endnote',j['text'],re.I):
        t=m.group();author=re.search(r'AUTHOR\s*=\s*\{([^}]+)',t,re.I);doi=re.search(r'DOI\s*=\s*\{([^}]+)',t,re.I)
        if author and 'Fischer, Jonas' in author[1] and doi:owned[ndoi(doi[1])]=t
    ids=['https://openalex.org/'+a for a in ['A5101449901','A5101449900','A5007776675','A5139301236','A5127120386']];proofs=[]
    for aid in ids:
        ws=[w for w in existing if any((a.get('author') or {}).get('id')==aid and a.get('raw_author_name')=='Jonas Fischer' and at_school(a) for a in w.get('authorships',[]))]
        hits=[w for w in ws if ndoi(w.get('doi')) in owned]
        if aid in ids[:3]:assert hits,(aid,'Exact owned DOI evidence required')
        else:
            assert ws
            for w in ws:
                a=next(a for a in w['authorships'] if (a.get('author') or {}).get('id')==aid)
                assert a['author']['orcid']=='https://orcid.org/0000-0002-6459-5053'
                assert any(a.get('raw_author_name')=='Bernt Schiele' for a in w['authorships'])
        proofs.append(dict(author=aid,work_ids=[w['id'] for w in ws],owned_dois=[w['doi'] for w in hits],basis='Exact owned full-author BibTeX DOI' if hits else 'Full MPI-INF byline and matching ORCID with the owned-bibliography-supported identity; named D2 coauthor and explainable-ML field reviewed'))
    decisions=read(OUT/'review-decisions.json');decisions['accepted']['Danupon Na Nongkai']=targets;decisions['accepted']['Jonas Fischer']=ids;decisions['held']=[n for n in decisions['held'] if n!='Jonas Fischer'];decisions['hold_reasons'].pop('Jonas Fischer',None)
    decisions['primary_identity_review']={'Danupon Na Nongkai':dict(url=d['url'],sha256=d['sha256'],orcid=orcid,quote='ORCID ID: http://orcid.org/'+orcid),'Jonas Fischer':dict(url=j['url'],sha256=j['sha256'],records=proofs,why='The owned profile explicitly describes both explainable ML and earlier Harvard gene-regulatory modeling; biomedical venues do not identify a namesake. Conflicting provider ORCIDs are not inherited as trusted identifiers.')}
    (OUT/'review-decisions.json').write_text(json.dumps(decisions,indent=2,ensure_ascii=False)+'\n');(OUT/'name-aliases.json').write_text(json.dumps(aliases,indent=2,ensure_ascii=False)+'\n')
    path=P.reviewed_path('census-overrides-school.json','mpg',code=OUT.parents[2]);ov=read(path)
    m=re.search(r'From August 2022: S\s*cientific Director, Algorithms and Complexity Department , Max-Planck-Institute for Informatics , Saarbrücken, Germany\.',d['text']);assert m
    ev=dict(url=d['url'],sha256=d['sha256'],quote=m.group(),kind='explicit_institute_directorship',observed=d['at'],reviewed_by=REVIEWER,reviewed_on='2026-12-06')
    periods=ov.setdefault('Danupon Na Nongkai',{}).setdefault('periods',[])
    if not any(q.get('start')=='2022-08' for q in periods):periods.append(dict(start='2022-08',end=None,evidence=[ev],why='Literal owned directorship start; no dates inferred from degree, grants or papers.'))
    m=re.search(r'Jonas Fischer \(Research Leader\) Dr\. Jonas Fischer',j['text']);assert m
    proof=dict(url=j['url'],sha256=j['sha256'],quote=m.group(),observed=j['at'][:4],kind='official_named_group_leader_point_observation',rank='Research Leader',reviewed_by=REVIEWER,reviewed_on='2026-12-06');years=ov.setdefault('Jonas Fischer',{}).setdefault('year_proofs',[])
    if not any(q.get('sha256')==proof['sha256'] and q.get('observed')==proof['observed'] for q in years):years.append(proof)
    path.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'identity-primary-originals.json.gz','wt') as f:json.dump([dict(sha256=sha,raw_base64=base64.b64encode(raw).decode()) for sha,raw in raws.items()],f)
    print('Reviewed publication-alias groups',len(aliases),'new director source records',len(added),'Jonas author fragments',len(ids))
if __name__=='__main__':main()

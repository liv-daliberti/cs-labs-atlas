"""Review a new rare-name PI identity using exact at-school authorship and DOI bibliography."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import atlas_paths as P
from pihier.common import ndoi

OUT=Path(os.environ['NW_REPORT'])
NAME='Sidhanth Mohanty'
PID='https://dblp.org/pid/222/2652'
AID='https://openalex.org/A5006210579'
def main():
    works=[json.loads(l) for l in gzip.open(OUT/'openalex-source-works.jsonl.gz','rt')]
    w=next(w for w in works if w['id']=='https://openalex.org/W7163988727')
    a=next(a for a in w['authorships'] if a['raw_author_name']==NAME)
    assert a['author']['id']==AID and a['raw_affiliation_strings']==['Northwestern University, Evanston, USA']
    persons=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons'];person=persons[PID]
    assert person['names']==[NAME] and not person.get('disambiguation')
    pub=next(p for p in person['pubs'] if p['key']=='conf/stoc/HsiehKKLMT26')
    assert any(ndoi(u)==ndoi(w['doi']) for u in pub['dois'] if isinstance(u,str)),pub
    assert any(n==NAME and o=='0000-0001-8794-7616' for n,o in pub['authors'])
    assert a['author']['orcid']=='https://orcid.org/0000-0001-8794-7616'
    xml=json.load(gzip.open(OUT/'integration-dblp-xml.json.gz','rt'))['profiles'][PID]
    assert hashlib.sha256(xml['body'].encode()).hexdigest()==xml['sha256'] and '<author>Sidhanth Mohanty</author>' in xml['body']
    work_sha=hashlib.sha256(json.dumps(w,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    ev=dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=work_sha,quote=NAME+' | '+a['raw_affiliation_strings'][0],source='Original frozen institution snapshot, exact full byline and Northwestern raw affiliation; identical DOI, title and theory coauthors in the unique original DBLP bibliography')
    path=P.reviewed_path('identity-bindings-school.json','northwestern',code=OUT.parents[2]);bindings=json.loads(path.read_text());before=json.loads(path.read_text());b=bindings.setdefault(NAME,{})
    assert not b.get('not_openalex') and not b.get('mixed_openalex')
    b.update(reviewed_by='codex-nw-second-20261207',reviewed_on='2026-12-06',why='Exact rare full name on a Northwestern authorship, matched by DOI and full theory bibliography in the official DBLP dump. Identity only; no appointment dates inferred.')
    b['openalex']=list(dict.fromkeys(b.get('openalex',[])+[AID]));b['dblp']=list(dict.fromkeys(b.get('dblp',[])+[PID]));b['openalex_evidence']=[ev]
    b['dblp_evidence']=dict(url=PID,dump=P.DBLP_DUMP_XML.name,sha256=xml['sha256'],quote='<author>Sidhanth Mohanty</author>',basis='exact_at_school_publication_doi_and_unique_bibliography')
    assert {n:v for n,v in before.items() if n!=NAME}=={n:v for n,v in bindings.items() if n!=NAME}
    path.write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n')
    proof=dict(pi=NAME,openalex=AID,dblp=PID,work=w['id'],doi=w['doi'],evidence=ev,dblp_evidence=b['dblp_evidence'],why=b['why'])
    (OUT/'identity-extension-review.json').write_text(json.dumps(proof,indent=2)+'\n')
    with gzip.open(OUT/'identity-extension-originals.json.gz','wt') as f:json.dump(dict(work=w,person=person,profile_xml=xml,matched_publication=pub),f,ensure_ascii=False)
    print('Reviewed exact source identity',NAME,AID,PID)
if __name__=='__main__':main()

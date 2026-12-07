"""Find low-volume provider authors on exact already-reviewed DBLP DOI bylines."""
import collections,gzip,hashlib,json,os,re
from pathlib import Path
import atlas_paths as P
from cs_related_candidates import works,school_test
from pihier.common import ndoi,work_sha
from pihier.names import Name
OUT=Path(os.environ['EDINBURGH_REPORT'])
def main():
    bindings=json.loads(P.data('identity-bindings-school.json','edinburgh').read_text());db=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons']
    wanted={};matchers={}
    for name,b in bindings.items():
        if b.get('openalex') or b.get('orcid') or not b.get('dblp'):continue
        persons=[db[pid] for pid in b['dblp'] if pid in db]
        names=[name]+b.get('aliases',[])+[re.sub(r'\s+\d{4}$','',n) for p in persons for n in p['names']]
        matchers[name]=Name(names)
        for p in persons:
            for pub in p['pubs']:
                if 2016<=int(pub.get('year') or 0)<=2026:
                    for doi in pub['dois']:wanted.setdefault(ndoi(doi),set()).add(name)
    school=school_test('edinburgh');found=[]
    with gzip.open(OUT/'low-volume-identity-originals.jsonl.gz','wt') as f:
        for w in works('edinburgh'):
            ns=wanted.get(ndoi(w.get('doi')),set())
            if not ns:continue
            for name in ns:
                for a in w.get('authorships',[]):
                    raw=a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or ''
                    if school(a) and matchers[name].match(raw):
                        found.append(dict(pi=name,author_id=(a.get('author') or {}).get('id'),raw_name=raw,orcid=(a.get('author') or {}).get('orcid'),
                            work=w['id'],doi=w.get('doi'),title=w.get('title'),year=w.get('publication_year'),sha256=work_sha(w),raw_affiliations=a.get('raw_affiliation_strings'),
                            reviewed_dblp=bindings[name]['dblp']))
                        f.write(json.dumps(w,ensure_ascii=False)+'\n')
    result=dict(proposals=found,by_pi={n:dict(collections.Counter(r['author_id'] for r in found if r['pi']==n)) for n in matchers})
    (OUT/'low-volume-identity-proposals.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()

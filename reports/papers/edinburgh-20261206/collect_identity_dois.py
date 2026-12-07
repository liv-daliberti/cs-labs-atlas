"""Recover original provider authorships for DOI links on an owned bibliography."""
import collections,gzip,hashlib,json,os,re,sqlite3,zlib
from pathlib import Path
from bs4 import BeautifulSoup
import oa_api
from cs_related_candidates import school_test
from pihier.common import ndoi,work_sha,norm_title
from pihier.names import Name
OUT=Path(os.environ['EDINBURGH_REPORT'])
def main():
    name=os.environ.get('EDINBURGH_DOI_TARGET','Ian Simpson')
    assert name in ['Ian Simpson','Adriana Sejfia']
    prefix='' if name=='Ian Simpson' else 'adriana-'
    url='https://homepages.inf.ed.ac.uk/tsimpson/publications/' if name=='Ian Simpson' else 'https://asejfia.github.io/publications.html'
    c=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    sha,raw=c.execute('select sha256,body from pages where url=? and status=200',(url,)).fetchone()
    raw=zlib.decompress(raw);assert hashlib.sha256(raw).hexdigest()==sha
    soup=BeautifulSoup(raw,'html.parser')
    dois=list(dict.fromkeys(ndoi(a['href']) for a in soup.select('a[href]') if re.search(r'https?://(?:dx\.)?doi.org/10\.',a['href'])))[:12]
    assert len(dois)>=3,dois
    cl=oa_api.Client(cap=5,kind='edinburgh-owned-bibliography-identity',floor=3000)
    doc,_=cl.get('works',dict(filter='doi:'+'|'.join(dois),per_page=200),kind='owned-bibliography-doi')
    matcher=Name(['T. Ian Simpson'] if name=='Ian Simpson' else [name]);school=school_test('edinburgh');props=[]
    with gzip.open(OUT/(prefix+'identity-doi-originals.json.gz'),'wt') as f:json.dump(doc,f,ensure_ascii=False)
    with gzip.open(OUT/'openalex-source-works.jsonl.gz','at') as f:
        for w in (doc or {}).get('results',[]):
            if ndoi(w.get('doi')) not in dois and not (len(norm_title(w.get('title')))>=30 and norm_title(w.get('title')) in norm_title(soup.get_text(' ',strip=True))):continue
            authors=[a for a in w.get('authorships',[]) if (school(a) or name=='Adriana Sejfia') and matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
            if not authors:continue
            f.write(json.dumps(w,ensure_ascii=False)+'\n')
            for a in authors:props.append(dict(pi=name,author_id=(a.get('author') or {}).get('id'),orcid=(a.get('author') or {}).get('orcid'),
                doi=w.get('doi'),title=w.get('title'),work=w['id'],sha256=work_sha(w),raw_name=a.get('raw_author_name'),raw_affiliations=a.get('raw_affiliation_strings'),
                primary_bibliography=dict(url=url,sha256=sha,literal_doi=ndoi(w.get('doi')))))
    result=dict(requested_dois=dois,calls=cl.requests,proposals=props,by_author=dict(collections.Counter(p['author_id'] for p in props)))
    (OUT/(prefix+'identity-doi-proposals.json')).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()

"""Apply individually reviewed exact owned bibliography and identifier decisions."""
import gzip,hashlib,json,os,re,sqlite3,zlib
from pathlib import Path
from pihier.common import norm_title
OUT=Path(os.environ['EDINBURGH_REPORT'])
def main():
    pages=[]
    for l in (OUT/'history-extra-results.jsonl').read_text().splitlines():
        r=json.loads(l)
        pages.extend(dict(pi=r['pi'],**p) for p in r['pages'] if p.get('status')==200 and p.get('text'))
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    def page(name,url):
        p=[p for p in pages if p['pi']==name and p['url']==url][-1]
        b=zlib.decompress(cache.execute('select body from pages where sha256=? and status=200',(p['sha256'],)).fetchone()[0])
        assert hashlib.sha256(b).hexdigest()==p['sha256']
        return p,b
    db=json.load(gzip.open(OUT/'dblp-persons.json.gz','rt'))['persons']
    d=json.loads((OUT/'review-decisions.json').read_text())
    for name,pid,url in [
        ('John Longley','https://dblp.org/pid/86/5303','https://homepages.inf.ed.ac.uk/jrl/Research/index.html'),
        ('Adriana Sejfia','https://dblp.org/pid/200/2638','https://asejfia.github.io/publications.html'),
        ('Nina Pardal','https://dblp.org/pid/243/7052','https://homepages.inf.ed.ac.uk/npardal/')]:
        p,b=page(name,url);txt=norm_title(p['text'])
        hits=[pub['title'] for pub in db[pid]['pubs'] if len(norm_title(pub['title']))>=30 and norm_title(pub['title']) in txt]
        literal=pid in b.decode('utf8','replace')
        assert literal or len(hits)>=3,(name,hits)
        d.setdefault('dblp_accepted',{})[name]=pid
        d.setdefault('dblp_review_evidence',{})[name]=[dict(url=url,sha256=p['sha256'],quote=pid if literal else '; '.join(hits[:3]),
            matched_original_titles=hits,literal_owned_pid=literal,why='Literal own personal DBLP hyperlink or at least three exact original publication titles on the owned personal bibliography. This establishes identity only; no date inference.')]
    # The identifier is a field of the author's own profile object, adjacent
    # to their own name/email; it is not an ORCID on a coauthor bibliography.
    url='https://jingjieli.me/assets/index-DnF8f9e5.js';p,b=page('Jingjie Li',url)
    match=re.search(r'orcid:"0000-0001-6611-7496"',b.decode());assert match
    d.setdefault('orcid_accepted',{})['Jingjie Li']=['0000-0001-6611-7496']
    d.setdefault('orcid_review_evidence',{})['Jingjie Li']=[dict(url=url,sha256=p['sha256'],quote=match.group(),why='Literal ORCID field of the own academic profile data, reached through its explicitly linked static asset. Four incompatible physics clusters remain rejected.')]
    if (OUT/'identity-doi-proposals.json').exists():
        probe=json.loads((OUT/'identity-doi-proposals.json').read_text())
        good=[a for a,count in probe['by_author'].items() if count>=3]
        assert len(good)==1,probe['by_author']
        d['accepted']['Ian Simpson']=good
        evidence=[r for r in probe['proposals'] if r['author_id'] in good]
        assert {r['orcid'] for r in evidence if r.get('orcid')}=={'https://orcid.org/0000-0003-0495-7187'}
        d.setdefault('orcid_accepted',{})['Ian Simpson']=['0000-0003-0495-7187']
        d.setdefault('orcid_review_evidence',{})['Ian Simpson']=evidence
        aliases=json.loads((OUT/'name-aliases.json').read_text());p,b=page('Ian Simpson','https://homepages.inf.ed.ac.uk/tsimpson/')
        assert 'T. Ian Simpson' in p['text']
        aliases['Ian Simpson']=dict(aliases=['T. Ian Simpson','T Ian Simpson'],review_status='reviewed_publication_name',
            evidence=[dict(url=p['url'],sha256=p['sha256'],quote='Barry Ryan , Riccardo Marioni and T. Ian Simpson',source='retained source-owned group homepage and its exact publication DOI authorships')],
            why='BioSS personal profile explicitly links this owned group; its bylines and original DOI metadata agree on this professional publication name and author ORCID. No faculty dates inferred.')
        (OUT/'name-aliases.json').write_text(json.dumps(aliases,indent=2,ensure_ascii=False)+'\n')
    (OUT/'review-decisions.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
    print('Reviewed remaining DBLP identities',d['dblp_accepted'],'owned ORCIDs',d['orcid_accepted'])
if __name__=='__main__':main()

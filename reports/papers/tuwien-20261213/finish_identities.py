"""Research-worker decisions from original owned identifiers/publication concordance."""
import base64
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
from pi_hierarchy import norm_title

r=Path(os.environ['TU_REPORT']).parent/'independent-identity'
db=json.load(gzip.open(r.parent/'report/dblp-persons.json.gz','rt'))['persons']
xml=json.load(gzip.open(r.parent/'report/integration-dblp-xml.json.gz','rt'))['profiles']
p=P.reviewed_path('identity-bindings-school.json','tuwien',code=Path.cwd());bindings=json.loads(p.read_text())
def original(file):
    src=json.loads((r/file).read_text());raw=base64.b64decode(src['raw_base64']);assert hashlib.sha256(raw).hexdigest()==src['sha256']
    return src,BeautifulSoup(raw,'html.parser')
def bind(name,pid,evidence,why):
    b=bindings.setdefault(name,{})
    b.update(dblp=[pid],reviewed_by='codex-tuwien-1213',reviewed_on='2026-12-13')
    b['orcid']=sorted(set(b.get('orcid',[]))|set(db[pid].get('orcid',[])))
    b['dblp_identity_review']=dict(decision='accepted_exact_owned_source_bridge',evidence=evidence,why=why,
                                    reviewed_by='codex-tuwien-1213',reviewed_on='2026-12-13')
    print(name,pid)
src,soup=original('owned-cerny-github.json');pid='https://dblp.org/pid/34/6556';a=soup.find('a',href=pid);assert a
assert soup.find('a',href='mailto:pavol.cerny@tuwien.ac.at')
bind('Pavol Cerny',pid,[dict(url=src['url'],sha256=src['sha256'],quote=str(a),name_quote='Pavol Černý',institutional_email='pavol.cerny@tuwien.ac.at')],
     'The named own homepage directly links this exact DBLP person. Its literal TU Wien personal email agrees with the separately retained official faculty profile. Accented spelling is retained as a source-owned alias.')
bindings['Pavol Cerny']['aliases']=list(dict.fromkeys(bindings['Pavol Cerny'].get('aliases',[])+['Pavol Černý']))
src,soup=original('official-guests.json');pid='https://dblp.org/pid/68/2809'
a=next(a for a in soup.select('a[href]')if 'tedre.name'in a['href']and'Matti Tedre'in a.get_text(' ',strip=True))
assert any('tedre.name'in u for u in db[pid]['urls'])
bind('Matti Tedre',pid,[dict(url=src['url'],sha256=src['sha256'],quote=str(a)),dict(url=pid,sha256=xml[pid]['sha256'],quote=next(u for u in db[pid]['urls']if'tedre.name'in u))],
     'The named university guest card explicitly links the owned homepage that the exact DBLP person also links; the University of Eastern Finland affiliation agrees. Guest presence does not establish regular TU Wien faculty employment.')
src,soup=original('owned-fiebig-mpi.json');pid='https://dblp.org/pid/150/5174';html=str(soup);evidence=[]
for pub in db[pid]['pubs']:
    for doi in pub.get('dois',[]):
        if doi in html:
            anchor=soup.find('a',href=lambda u:u and doi in u)
            evidence.append(dict(url=src['url'],sha256=src['sha256'],quote=str(anchor)if anchor else doi,publication_title=pub['title'],publication_doi=doi))
            break
assert len(evidence)>=2
bind('Tobias Fiebig',pid,evidence[:5],
     'The named primary institutional personal bibliography credits multiple exact original DOIs in this DBLP person bibliography. The separately retained TU Wien appointment source identifies the same new professor. Earlier global bibliography entries remain distinct from TU Wien appointments.')
# A full owned publication list may establish a sparsely indexed identity.
obs=json.loads((r/'owned-profile-observations.json').read_text());orig=json.load(gzip.open(r/'owned-profile-originals.json.gz','rt'))
rec=next(x for x in obs if x['pi']=='Wolfgang Hofkirchner');raw=base64.b64decode(orig[rec['sha256']]['raw_base64']);assert hashlib.sha256(raw).hexdigest()==rec['sha256']
soup=BeautifulSoup(raw,'html.parser');pid='https://dblp.org/pid/02/2124';evidence=[]
for pub in db[pid]['pubs']:
    for li in soup.find_all('li'):
        text=li.get_text(' ',strip=True)
        if norm_title(pub['title'])in norm_title(text) and 'hofkirchner'in text.lower().split(pub['title'].split()[0].lower())[0]:
            evidence.append(dict(url=rec['capture_url']or rec['final_url'],sha256=rec['sha256'],quote=text,publication_title=pub['title'],publication_dois=pub.get('dois',[])))
            break
if evidence:bind('Wolfgang Hofkirchner',pid,evidence[:5],
                'The named official faculty profile credits these exact publications with Hofkirchner in the literal citation byline. They agree with the retained exact DBLP person bibliography; supervised students’ theses are excluded as authorship evidence.')
p.write_text(json.dumps(bindings,ensure_ascii=False,indent=2)+'\n')
dst=r.parent/'private'/P.reviewed_rel('tuwien','identity-bindings-school.json');shutil.copy2(p,dst)

"""Bind only literal named official ORCID declarations and one dated role point."""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
from bs4 import BeautifulSoup
import atlas_paths as P
from pi_hierarchy import toks

out=Path(os.environ['TU_REPORT'])
review=out.parent/'independent-identity'
observations=json.loads((review/'owned-profile-observations.json').read_text())
originals=json.load(gzip.open(review/'owned-profile-originals.json.gz','rt'))
p=P.reviewed_path('identity-bindings-school.json','tuwien',code=Path.cwd())
bindings=json.loads(p.read_text())if p.exists()else{}
changes=[]
for rec in observations:
    raw=base64.b64decode(originals[rec['sha256']]['raw_base64'])
    assert hashlib.sha256(raw).hexdigest()==rec['sha256']
    html=gzip.decompress(raw)if raw.startswith(b'\x1f\x8b')else raw
    soup=BeautifulSoup(html,'html.parser');orcid_evidence={}
    for script in soup.select('script[type="application/ld+json"]'):
        obj=json.loads(script.get_text())
        if isinstance(obj,dict)and obj.get('@type')=='Person'and toks(obj.get('name'))==toks(rec['pi']):
            for url in obj.get('sameAs',[]):
                if isinstance(url,str)and url.startswith('https://orcid.org/'):
                    orcid_evidence[url.rsplit('/',1)[-1]]=dict(quote=script.get_text(),kind='named_person_schema_sameAs')
    for anchor in soup.select('a[href]'):
        url=anchor['href']
        label=anchor.get('title')or next((span.get_text(' ',strip=True)for span in anchor.find_all('span')if span.get_text(' ',strip=True).startswith('ORCID iD of ')),'')
        if url.startswith('https://orcid.org/')and label.startswith('ORCID iD of ')and toks(label[len('ORCID iD of '):])==toks(rec['pi']):
            orcid_evidence[url.rsplit('/',1)[-1]]=dict(quote=str(anchor),kind='literal_named_orcid_anchor')
    if not orcid_evidence:continue
    assert len(orcid_evidence)==1,rec['pi']
    b=bindings.setdefault(rec['pi'],{})
    b['orcid']=sorted(set(b.get('orcid',[]))|set(orcid_evidence))
    b['orcid_evidence']=[dict(url=rec['capture_url']or rec['final_url'],sha256=rec['sha256'],orcid=orc,**ev)for orc,ev in orcid_evidence.items()]
    b['reviewed_by']='codex-tuwien-1213';b['reviewed_on']='2026-12-13'
    b['why_orcid']='The named official Person schema or an individually named ORCID anchor declares this exact identifier. Other identifiers on shared group pages are excluded.'
    changes.append(dict(pi=rec['pi'],orcid=b['orcid'],evidence=b['orcid_evidence']))
year=json.loads((out.parent/'independent-dates/ina-2025-source.json').read_text())
year.pop('pi');year.update(supported_role_year=2025,emeritus=True,visiting=False,reviewed_by='codex-tuwien-1213',reviewed_on='2026-12-13')
b=bindings.setdefault('Ina Wagner',{});b['year_proofs']=[year]
p.write_text(json.dumps(bindings,ensure_ascii=False,indent=2)+'\n')
(out/'owned-identity-candidate.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(official_orcid_bindings=len(changes),single_year_role_proofs=1)),flush=True)

"""Isolated original/capture/literal-ownership checks for one exact Wang work."""
import hashlib
import json
from pathlib import Path
import sqlite3
import zlib
from bs4 import BeautifulSoup
import pymupdf
q=Path('/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/ntu-wang-currentwork-1207')
r=Path('/n/fs/resemble/homogenizing-science/scratch/stage5-ntu-wang-currentwork-independent-20261207')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();space=lambda t:' '.join(t.split())
p=q/'wang-current2026-single-work-proposal.json';assert sha(p)=='0b6fe700a57be9402f3a897994f468c4ddb93f183f9264723de66713960e4d19';a=json.loads(p.read_text())
index=json.loads((r/'fresh-original-checks.json').read_text());sources={e['role']:e for e in index}
for e in index:assert sha(Path(e['original']))==e['sha256'];assert sha(Path(e['view']))==e['view_sha256']
d=pymupdf.open(sources['actual_primary_pdf']['original']);page=space(d[0].get_text());assert len(d)==27
assert space(a['proposed_publication_entry']['quote']) in page
for author in a['complete_byline']:assert author in page
assert 'Li-Lian Wang†' in page and space(a['individual_author_evidence']['quote']) in page
assert '†Division of Mathematical Sciences' in page and 'Email: lilian@ntu.edu.sg.' in page
assert '‡Corresponding author.' in page and 'Email: zhongjian.wang@ntu.edu.sg.' in page
assert 'June 2, 2026' in page and a['source_version_and_date_parts']['actual_pdf_margin'] in page
abstract=space(Path(sources['actual_primary_abs']['view']).read_text());assert 'Submitted on 16 Mar 2026' in abstract and 'last revised 30 May 2026' in abstract and 'this version, v2' in abstract
assert a['proposed_publication_entry']['title'] in abstract and 'https://doi.org/10.48550/arXiv.2603.14798' in abstract
assert 'doi' not in a['proposed_publication_entry']
official=BeautifulSoup(Path(sources['official_owner_source']['original']).read_bytes(),'html.parser');ot=space(official.get_text(' ',strip=True));at=ot.index('WANG Li-Lian');assert 'Email: lilian@ntu.edu.sg' in ot[at:at+450]
assert 'mailto:lilian@ntu.edu.sg' in {x['href'] for x in official.find_all('a',href=True)}
assert 'https://personal.ntu.edu.sg/lilian' in {x['href'] for x in official.find_all('a',href=True)}
home=space(Path(sources['owned_owner_source']['view']).read_text());assert 'WANG Li-Lian' in home and 'Email: lilian@ntu.edu.sg' in home and 'Division of Mathematical Sciences' in home
assert 'Sept. 2021 Professor of Applied Mathematics' in home and 'Last updated on September 2021.' in home
con=sqlite3.connect('file:'+str(q/'captures.sqlite')+'?mode=ro',uri=True);captured=[]
for key in ['actual_primary_abs','actual_primary_pdf']:
 e=a[key];row=con.execute('select status,sha256,raw_zlib,fetched_at from live where url=?',(e['url'],)).fetchone();assert row and row[0]==200 and row[1]==e['sha256'];body=zlib.decompress(row[2]);assert body==Path(e['original']).read_bytes() and hashlib.sha256(body).hexdigest()==e['sha256'];captured.append(dict(url=e['url'],status=row[0],sha256=row[1],fetched_at=row[3],decompressed_original_byte_equal=True))
con.close();result=dict(proposal_sha256=sha(p),capture_receipt_sha256=sha(q/'capture-receipt.json'),originals=index,pdf_pages=27,exact_original_page1=page,actual_official_person_block=ot[at:at+450],official_owner_link='https://personal.ntu.edu.sg/lilian',captures=captured,all4originals_unchanged=True,scope='Mechanical original integrity, literal target/account/unit/byline and distinct sourceversion/date checks. Scientific verdict separate; no raw recovery or faculty-period approval.')
(r/'exact-original-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Verified4primaryoriginals;exact3authorpage1;target†ownNTU/account;2HTTP200byteequalcaptures;datesdistinct;DOIomitted.')

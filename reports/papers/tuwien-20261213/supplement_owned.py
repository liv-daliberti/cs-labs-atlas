"""Retain current owned Feischl/Fiebig publications beyond the bulk-index cutoffs."""
import base64
import csv
import hashlib
import json
import os
import re
from pathlib import Path
from bs4 import BeautifulSoup

out=Path(os.environ['TU_REPORT']);root=out.parent/'independent-identity';rows=[]
for name,file in [('Michael FEISCHL','official-feischl.json'),('Tobias Fiebig','owned-fiebig-mpi.json')]:
    src=json.loads((root/file).read_text());raw=base64.b64decode(src['raw_base64']);assert hashlib.sha256(raw).hexdigest()==src['sha256'];soup=BeautifulSoup(raw,'html.parser')
    if name=='Michael FEISCHL':
        heading=next(h for h in soup.select('h2')if h.get_text(' ',strip=True)=='Publications')
        container=next(parent for parent in heading.parents if parent.find('li'));items=container.find_all('li')
    else:items=[item.find_parent(class_='row')for item in soup.select('div.ist_publ_item')]
    for item in items:
        citation=item.get_text(' ',strip=True)
        years=[int(y)for y in re.findall(r'(?<!\d)(20\d\d)(?!\d)',citation)]
        apa=re.search(r'\((20\d\d)\)',citation)
        year=int(apa[1])if apa else(2026 if 'IMC ’26'in citation else(years[-1]if years else None))
        if not year or not 2016<=year<=2026:continue
        urls=list(dict.fromkeys(a['href']for a in item.select('a[href]')if any(x in a['href']for x in ['doi.org/','arxiv.org/','hdl.handle.net/'])))
        if not urls:continue
        strong=item.find('strong')
        title=strong.get_text(' ',strip=True)if strong else citation.split(').',1)[-1].split(' In ',1)[0].strip()
        rows.append(dict(pi=name,year=year,title=title,paper_url=urls[0],all_urls=json.dumps(urls),citation=citation,source_url=src['url'],source_sha256=src['sha256'],status='named_owned_publication_candidate'))
fields=['pi','year','title','paper_url','all_urls','citation','source_url','source_sha256','status']
with(out/'supplement-owned-publications.csv').open('w',newline='')as stream:
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
print(json.dumps(dict(owned_supplement_entries=len(rows),people=sorted({r['pi']for r in rows}))))

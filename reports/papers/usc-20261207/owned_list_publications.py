"""Extract explicit linked citations from the identified faculty member's own page."""
import base64
import csv
import gzip
import json
import os
import re
import zlib
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import school_web as W
from pihier.common import ndoi

OUT=Path(os.environ['USC_REPORT'])

def main():
    index=json.loads((OUT/'primary-source-index.json').read_text())['sources']
    source=next(s for s in index if s['pi']=='Xiaohui Chen'and s['url']=='https://the-xiaohuichen.github.io/publications/')
    doc=json.load(gzip.open(OUT/source['source_file'],'rt'))
    soup=BeautifulSoup(W.body(zlib.compress(base64.b64decode(doc['raw_base64']))),'html.parser')
    rows=[];held=[]
    for item in soup.select('ol.bibliography > li'):
        title=item.select_one('.title');author=item.select_one('.author');periodical=item.select_one('.periodical');bib=item.select_one('.bibtex')
        assert title is not None and author is not None
        assert any('Xiaohui Chen'==em.get_text(' ',strip=True)for em in author.select('em'))
        title=title.get_text(' ',strip=True);authors=author.get_text(' ',strip=True)
        citation=bib.get_text(' ',strip=True)if bib else''
        year=re.search(r'\byear\s*=\s*\{?(\d{4})',citation)
        if not year:year=re.search(r'\b(20\d{2})\b',periodical.get_text(' ',strip=True)if periodical else'')
        assert year,('Citation has no explicit year',title)
        year=int(year.group(1))
        if not 2016<=year<=2026:continue
        links=[urljoin(source['url'],a['href'])for a in item.select('.links a[href]')if a.get('href')]
        links=[u for u in links if u.startswith(('http://','https://'))and not u.startswith(source['url']+'#')]
        if not links:held.append(dict(title=title,year=year,reason='No explicit paper link'));continue
        url=links[0];doi_match=re.search(r'\bdoi\s*=\s*\{([^}]+)\}',citation)
        doi=ndoi(doi_match.group(1))if doi_match else next((ndoi(u)for u in links if 'doi.org/'in u),'')
        arxiv=next((re.search(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})',u)for u in links if re.search(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})',u)),None)
        if not doi and arxiv:doi='10.48550/arxiv.'+arxiv.group(1)
        rows.append(dict(pi='Xiaohui Chen',year=year,title=title,doi=doi,paper_url=url,authors=authors,type='preprint'if arxiv else'article',venue=periodical.get_text(' ',strip=True)if periodical else'',source_url=source['url'],source_sha256=source['sha256'],source_file=source['source_file'],citation=citation))
    assert rows
    with(OUT/'owned-list-publications.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (OUT/'owned-list-review.json').write_text(json.dumps(dict(pi='Xiaohui Chen',source_url=source['url'],sha256=source['sha256'],original_file=source['source_file'],linked_in_window_citations=len(rows),held=held,scope='Independently owned named research citations with explicit publication year and paper links. No mixed provider cluster or USC affiliation/appointment is inferred.'),indent=2)+'\n')
    print('Owned in-window linked citations',len(rows),'held missing links',len(held),flush=True)

if __name__=='__main__':main()

"""Check literal links on Yi Liu's owned publication page, preserving originals."""
import base64
import collections
import gzip
import hashlib
import json
import os
import re
from pathlib import Path

from bs4 import BeautifulSoup
import oa_api
import school_web as W
from pihier.common import TODAY, ndoi, norm_title
from pihier.names import Name
from staged_fetch import Fetcher

OUT = Path(os.environ['STONYBROOK_REPORT'])


def main():
    url = 'https://jacoblau0513.github.io/publication'
    fetcher = Fetcher(OUT / 'history-captures.sqlite')
    page = fetcher.get(url)
    assert page['status'] == 200, page.get('note')
    raw = page['body']
    assert hashlib.sha256(raw).hexdigest() == page['sha256']
    soup = BeautifulSoup(W.body(__import__('zlib').compress(raw)), 'html.parser')
    text = soup.get_text(' ', strip=True)
    dois = []
    for a in soup.find_all('a', href=True):
        href = a['href']
        m = re.search(r'doi.org/(10\.[^?#\s]+)', href)
        if m:
            dois.append(ndoi(m[1]))
        m = re.search(r'arxiv.org/(?:abs|pdf)/(\d{4}\.\d{4,5})', href)
        if m:
            dois.append('10.48550/arxiv.' + m[1])
    client = oa_api.Client(cap=30, kind='stonybrook-yi-owned-publications', floor=3000)
    records, leads = [], collections.defaultdict(list)
    for doi in list(dict.fromkeys(dois))[:12]:
        doc, _ = client.get('works', dict(filter='doi:https://doi.org/' + doi, per_page=10), kind='primary-owned-exact-doi')
        for work in (doc or {}).get('results', []):
            if ndoi(work.get('doi')) != doi or str(work.get('publication_date') or '') > TODAY:
                continue
            if len(norm_title(work.get('title') or '')) < 30 or norm_title(work['title']) not in norm_title(text):
                continue
            authors = [a for a in work.get('authorships', []) if Name(['Yi Liu']).match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
            if not authors:
                continue
            records.append(dict(record=work, doi=doi, authorships=authors))
            for a in authors:
                aid = (a.get('author') or {}).get('id')
                if aid:
                    leads[aid].append(dict(doi=doi, work=work['id'], title=work['title']))
    with gzip.open(OUT / 'yi-owned-publications.json.gz', 'wt') as f:
        json.dump(dict(url=url, sha256=page['sha256'], raw_base64=base64.b64encode(raw).decode(), text=text, calls=client.requests, leads=dict(leads), records=records), f)
    print('Yi Liu primary-owned exact-title/DOI leads', dict(leads), flush=True)


if __name__ == '__main__':
    main()

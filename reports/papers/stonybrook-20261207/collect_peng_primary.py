"""Retain Peng Zhang's literal official publication page for mixed-cluster review."""
import base64
import gzip
import hashlib
import json
import os
import re
import urllib.parse as U
import zlib
from pathlib import Path

from bs4 import BeautifulSoup
import school_web as W
from staged_fetch import Fetcher

OUT = Path(os.environ['STONYBROOK_REPORT'])


def main():
    url = 'https://www.ece.stonybrook.edu/~pzhang/paper.html'
    fetcher = Fetcher(OUT / 'history-captures.sqlite')
    queue = [url,
             'https://researchconnect.stonybrook.edu/en/publications/reachable-optimal-power-flow/',
             'https://researchconnect.stonybrook.edu/en/publications/hamiltonian-grid-forming-methodology-and-applications-for-ibr-ric/',
             'https://researchconnect.stonybrook.edu/en/persons/p-zhang/']
    pages = []
    for target in queue:
        if len(pages) >= 5:
            break
        page = fetcher.get(target)
        meta = {k: page.get(k) for k in ['url', 'status', 'sha256', 'at', 'note']}
        if page.get('status') != 200:
            pages.append(meta)
            continue
        raw = page['body']
        assert hashlib.sha256(raw).hexdigest() == page['sha256']
        soup = BeautifulSoup(W.body(zlib.compress(raw)), 'html.parser')
        meta.update(text=soup.get_text(' ', strip=True), raw_base64=base64.b64encode(raw).decode())
        pages.append(meta)
        if target == url:
            for a in soup.find_all('a', href=True):
                label = a.get_text(' ', strip=True)
                child = U.urljoin(target, a['href'])
                if re.fullmatch(r'home|biography|bio|about|about me', label, re.I) and U.urlsplit(child).hostname == U.urlsplit(url).hostname and child not in queue:
                    queue.append(child)
    with gzip.open(OUT / 'peng-owned-publications.json.gz', 'wt') as f:
        json.dump(dict(pages=pages), f, ensure_ascii=False)
    print([(p['url'], p['status'], len(p.get('text', ''))) for p in pages], flush=True)


if __name__ == '__main__':
    main()

"""Retain registrar-linked annual catalogues for explicit year-by-year faculty review."""
import base64
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import time
import zlib
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import staged_fetch
from staged_fetch import Fetcher

OUT = Path(os.environ['UCR_REPORT'])
ARCHIVE = 'https://registrar.ucr.edu/resources/archives'
RETAINED = Path('/n/fs/resemble/homogenizing-science/scratch/cohort-stage3-1204/home-prep-ucr/FROZEN-school-captures.sqlite')


def main():
    staged_fetch.MAX_BYTES = 60_000_000
    kit = Fetcher(OUT / 'catalogue-captures.sqlite', deadline=time.time() + 2100)
    page = kit.get(ARCHIVE)
    assert page.get('status') == 200, page.get('note')
    soup = BeautifulSoup(page.get('decoded_body', page['body']), 'html.parser')
    targets = []
    for tr in soup.select('tr'):
        match = re.match(r'\s*(20\d\d)', tr.get_text(' ', strip=True))
        if not match or not 2016 <= int(match[1]) <= 2026:
            continue
        links = [a for a in tr.find_all('a', href=True) if a.get_text(' ', strip=True) == 'PDF']
        if links:
            targets.append(dict(year=int(match[1]), url=urljoin(ARCHIVE, links[0]['href'])))
    assert len({r['year'] for r in targets}) == 11, targets
    (OUT / 'catalogue-targets.json').write_text(json.dumps(targets, indent=2) + '\n')

    def fetch(target):
        path = OUT / ('catalogue-' + str(target['year']) + '.json.gz')
        if path.exists():
            return json.load(gzip.open(path, 'rt'))
        conn = sqlite3.connect(RETAINED.as_uri() + '?mode=ro', uri=True)
        row = conn.execute('select sha256,raw_zlib,fetched_at from live where url=? and status=200', (target['url'],)).fetchone()
        conn.close()
        if row:
            raw = zlib.decompress(row[1])
            r = dict(body=raw, sha256=row[0], at=row[2], status=200, note='retained official catalogue bytes')
        else:
            r = kit.get(target['url'])
        doc = dict(target, status=r.get('status'), note=r.get('note'), sha256=r.get('sha256'), at=r.get('at'), final_url=r.get('final_url'))
        if r.get('status') == 200 and 'truncated' not in (r.get('note') or ''):
            raw = r['body']
            assert hashlib.sha256(raw).hexdigest() == r['sha256']
            body = r.get('decoded_body', raw)
            if body.startswith(b'%PDF'):
                text = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', '-', '-'], input=body, capture_output=True, check=True, timeout=180).stdout.decode('utf8', 'replace')
                doc.update(raw_base64=base64.b64encode(raw).decode(), pages=text.split('\f'))
        with gzip.open(path, 'wt') as f:
            json.dump(doc, f, ensure_ascii=False)
        return {k: v for k, v in doc.items() if k not in ['raw_base64', 'pages']}

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(fetch, targets):
            print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()

"""Retain primary sources for the owner-requested missing-link audit."""
import base64
import concurrent.futures
import gzip
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

import school_config as S
from staged_fetch import Fetcher

OUT = Path(os.environ['RUTGERS_REPORT'])


def main():
    targets = json.loads((OUT / 'takeover-source-targets.json').read_text())
    kit = Fetcher(OUT / 'takeover-captures.sqlite', deadline=time.time() + 1200)
    for host in ['cs.rutgers.edu', 'www.cs.rutgers.edu', 'comminfo.rutgers.edu', 'www.comminfo.rutgers.edu']:
        kit.block(host, 'Retained charter access hold; no redirect bypass')
    previous = {}
    path = OUT / 'takeover-sources.json'
    if path.exists():
        previous = {r['url']: r for r in json.loads(path.read_text())}

    def fetch(target):
        url = target['url']
        if url in previous:
            return previous[url]
        if S.host_use('rutgers', urlsplit(url).hostname) != 'live':
            return dict(target, status=None, note='Charter host access hold')
        r = kit.get(url)
        result = dict(target, **{k: r.get(k) for k in ['status', 'sha256', 'at', 'final_url', 'note']})
        if r.get('status') != 200 or 'truncated' in (r.get('note') or ''):
            return result
        raw = r['body']
        assert hashlib.sha256(raw).hexdigest() == r['sha256']
        body = r.get('decoded_body', raw)
        if body.startswith(b'%PDF') or 'pdf' in (r.get('content_type') or ''):
            proc = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', '-', '-'], input=body, capture_output=True, timeout=90, check=True)
            text = proc.stdout.decode('utf8', 'replace')
        else:
            soup = BeautifulSoup(body, 'html.parser')
            for tag in soup(['script', 'style', 'noscript']):
                tag.decompose()
            text = soup.get_text(' ', strip=True)
        result.update(text=text, raw_base64=base64.b64encode(raw).decode())
        return result

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(fetch, targets):
            results.append(r)
            path.write_text(json.dumps(results, indent=1, ensure_ascii=False) + '\n')
            print(json.dumps({k: r.get(k) for k in ['pi', 'url', 'status', 'note']}), flush=True)
    with gzip.open(OUT / 'takeover-primary-originals.json.gz', 'wt') as f:
        json.dump(results, f, ensure_ascii=False)
    print('Retained primary sources', sum(r.get('status') == 200 for r in results), '/', len(results), flush=True)


if __name__ == '__main__':
    main()

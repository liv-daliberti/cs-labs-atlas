"""Follow literal English-directory links from archived WHU faculty profiles; retain original sources only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urljoin, urlsplit

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from bs4 import BeautifulSoup

out = P.SCRATCH / 'whu-stage5-close-20261208'
db = out / 'english-directory.sqlite'
assert not db.exists(), 'Use a separately named successor for a new probe.'
shutil.copy2(P.data('school-captures.sqlite', 'whu'), db)
W.wb.db_path = lambda school: str(db)
c = W.wb.db('whu')
q = ['http://cs.whu.edu.cn/plus/list.php?tid=51', 'http://cs.whu.edu.cn/aspx/enmain/']
seen = set()
results = []
folder = out / 'english-directory-originals'
folder.mkdir(exist_ok=True)
while q and len(seen) < 7:
    url = q.pop(0)
    if url in seen:
        continue
    seen.add(url)
    rows = W.cdx_rows(c, url, frm='2016', to='2026', collapse='timestamp:4')
    last = c.execute('select status from cdx order by fetched_at desc limit 1').fetchone()
    print('ENGLISH_CDX', url, len(rows), last, flush=True)
    if last and last[0] in (401, 403, 429, 999):
        raise SystemExit('Archive access refusal; no retry or alternate route.')
    if not rows:
        continue
    row = min(rows, key=lambda r: r['timestamp'])
    cap, status, sha, _ = W.capture(c, row['timestamp'], row['original'], url, 'CS')
    if status in (401, 403, 429, 999):
        raise SystemExit('Archive access refusal; no retry or alternate route.')
    if status != 200:
        continue
    raw = W.body(c.execute('select raw_zlib from captures where capture_url=?', (cap,)).fetchone()[0])
    assert hashlib.sha256(raw).hexdigest() == sha
    dest = folder / sha
    dest.write_bytes(raw)
    soup = BeautifulSoup(raw, 'html.parser')
    for tag in soup(['script', 'style', 'noscript']):
        tag.decompose()
    links = [dict(text=a.get_text(' ', strip=True), url=urljoin(row['original'], a['href'])) for a in soup.select('a[href]')]
    text = ' '.join(soup.get_text(' ', strip=True).split())
    results.append(dict(url=cap, original_url=row['original'], observed=row['timestamp'], status=status,
                        sha256=sha, source_file=str(dest), text=text, links=links))
    (out / 'english-directory-sources.json').write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    for link in links:
        if any(s in link['text'].lower() for s in ('faculty', 'professor')) and urlsplit(link['url']).hostname in ('cs.whu.edu.cn', 'www.cs.whu.edu.cn') and link['url'] not in seen and link['url'] not in q:
            q.append(link['url'])
c.close()
print('ENGLISH_DIRECTORY_PROBE_FINISHED', len(results), flush=True)

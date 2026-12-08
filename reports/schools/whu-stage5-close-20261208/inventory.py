"""Index retained original WHU sources and name-query candidates without changing scientific inputs."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from bs4 import BeautifulSoup
from pypinyin import lazy_pinyin

out = P.SCRATCH / 'whu-stage5-close-20261208'
out.mkdir(exist_ok=True)
prior = P.SCRATCH / 'stage5-whu-native-20261207' / 'four-reviewed-resume-20261208'
gates = json.loads((prior / 'gates.json').read_text())
names = sorted({i.split(':')[0] for i in gates['5']['items']})
index = {n: dict(name=n, findings=[i for i in gates['5']['items'] if i.startswith(n + ':')], sources=[], candidate_pids=[]) for n in names}
queries = {}
for name in names:
    parts = lazy_pinyin(name)
    queries[name] = {''.join(parts).lower(), ''.join(parts[1:] + parts[:1]).lower()}
roots = sorted({p for p in P.SCRATCH.iterdir() if p.is_dir() and 'whu' in p.name and not p.name.startswith('stage5-whu-native')})
dbs = {P.data('school-captures.sqlite', 'whu')}
for root in roots:
    dbs.update(root.glob('*.sqlite'))
    dbs.update(root.glob('*/*.sqlite'))
for db in sorted(dbs):
    try:
        c = sqlite3.connect('file:' + str(db) + '?mode=ro', uri=True)
        tables = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
        for table in sorted(tables & {'live', 'captures'}):
            cols = {r[1] for r in c.execute('pragma table_info(' + table + ')')}
            urlcol = 'url' if 'url' in cols else 'capture_url'
            status = 'status' if 'status' in cols else 'http_status'
            if not {'raw_zlib', 'sha256'} <= cols:
                continue
            for url, code, sha, raw in c.execute(f'select {urlcol},{status},sha256,raw_zlib from {table} where {status}=200'):
                if not raw:
                    continue
                body = zlib.decompress(raw)
                if hashlib.sha256(body).hexdigest() != sha:
                    continue
                soup = BeautifulSoup(body, 'html.parser')
                for tag in soup(['script', 'style', 'noscript']):
                    tag.decompose()
                title = soup.title.get_text(' ', strip=True) if soup.title else ''
                text = ' '.join(soup.get_text(' ', strip=True).split())
                for name in names:
                    own = name in title.replace(' ', '') or ('姓名：' + name) in text.replace(' ', '')
                    if not own:
                        continue
                    if any(x['sha256'] == sha for x in index[name]['sources']):
                        continue
                    links = [dict(text=a.get_text(' ', strip=True), url=W.urllib.parse.urljoin(url, a.get('href', ''))) for a in soup.select('a[href]')]
                    index[name]['sources'].append(dict(db=str(db), table=table, url=url, sha256=sha, title=title, text=text, links=links))
        c.close()
    except (sqlite3.Error, OSError, ValueError, zlib.error) as exc:
        print('SOURCE_READ_ERROR', str(db), str(exc), flush=True)
    print('INDEXED_DB', str(db), flush=True)
corpora = {P.data('dblp-dump-persons-school.json.gz', 'whu')}
for root in roots:
    corpora.update(root.glob('*persons*.json.gz'))
seen = set()
for corpus in sorted(corpora):
    try:
        data = json.loads(gzip.decompress(corpus.read_bytes()))
        people = data.get('persons', {})
        if not isinstance(people, dict):
            continue
        for pid, person in people.items():
            for name in names:
                if any(re.sub('[^a-z]', '', n.lower()) in queries[name] for n in person.get('names', [])):
                    token = (name, pid)
                    if token not in seen:
                        seen.add(token)
                        index[name]['candidate_pids'].append(dict(pid=pid, corpus=str(corpus), names=person.get('names'), urls=person.get('urls'), affiliations=person.get('affiliations'), n_pubs=len(person.get('pubs') or []), n_window=sum(2016 <= (p.get('year') or 0) <= 2026 for p in person.get('pubs') or []), record_sha256=person.get('record_sha256'), discovery_only=True))
    except (OSError, ValueError, TypeError) as exc:
        print('CORPUS_READ_ERROR', str(corpus), str(exc), flush=True)
(out / 'retained-inventory.json').write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')
print('INVENTORY_DONE', {n: dict(sources=len(x['sources']), candidates=len(x['candidate_pids'])) for n, x in index.items()}, flush=True)

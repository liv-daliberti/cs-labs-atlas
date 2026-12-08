"""Read every retained WHU sweep page for unresolved literal-name leads; no identity admissions."""
import collections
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
from pypinyin import lazy_pinyin

out = P.SCRATCH / 'whu-stage5-close-20261208'
index = json.loads((out / 'retained-inventory.json').read_text())
forms = collections.defaultdict(set)
fold = lambda s: re.sub(r'[^a-z\u4e00-\u9fff]', '', s.lower())
for name in index:
    words = lazy_pinyin(name)
    for form in (name, ''.join(words), ''.join(words[1:] + words[:1])):
        forms[fold(form)].add(name)
    for p in index[name]['candidate_pids']:
        for n in p['names']:
            forms[fold(re.sub(r' \d{4}$', '', n))].add(name)
by_person = {n: [] for n in index}
source = P.data('openalex-sweep.sqlite', 'whu')
before = dict(bytes=source.stat().st_size, modified_ns=source.stat().st_mtime_ns)
c = sqlite3.connect('file:' + str(source) + '?mode=ro', uri=True)
pages, total = [], 0
for year, page, body in c.execute('select year,page,body from pages order by year,page'):
    works = json.loads(zlib.decompress(body))
    if isinstance(works, dict):
        works = works['results']
    sha = hashlib.sha256(body).hexdigest()
    pages.append(dict(year=year, page=page, rows=len(works), compressed_sha256=sha))
    total += len(works)
    for work in works:
        matches = collections.defaultdict(list)
        for pos, auth in enumerate(work.get('authorships') or []):
            names = [auth.get('raw_author_name') or '', (auth.get('author') or {}).get('display_name') or '']
            for n in set().union(*(forms.get(fold(x), set()) for x in names)):
                matches[n].append(pos)
        for n, positions in matches.items():
            by_person[n].append(dict(source_page=dict(year=year, page=page, compressed_sha256=sha), exact_name_positions=positions, original_work=work))
    if len(pages) % 100 == 0:
        print('SCANNED', len(pages), total, flush=True)
c.close()
assert before == dict(bytes=source.stat().st_size, modified_ns=source.stat().st_mtime_ns)
folder = out / 'retained-work-leads'
folder.mkdir(exist_ok=True)
summary = {}
for n, rows in by_person.items():
    path = folder / (n + '.json.gz')
    path.write_bytes(gzip.compress(json.dumps(rows, ensure_ascii=False).encode()))
    summary[n] = dict(rows=len(rows), path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
receipt = dict(source=str(source), source_stat=before, total_pages=len(pages), total_works=total, pages=pages,
               cases=summary, source_unchanged=True, status='Complete retained literal-name lead inventory; pinyin and namesakes are unreviewed; no negative conclusion or scientific mutation.')
(out / 'retained-work-scan.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('RETAINED_SCAN_FINISHED', total, {n: len(rows) for n, rows in by_person.items()}, flush=True)

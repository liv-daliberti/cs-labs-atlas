"""Read retained institutional works for finite full-name/initial discovery forms."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import unicodedata
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
out = W.P.SCRATCH / 'first40-stage05-20261203/pku-fuqing-source-1207'
target = out / 'institution-work-discovery.json.gz'
assert not target.exists()
source = W.P.data('openalex-sweep.sqlite', 'pku')
before = source.stat()

def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKC', value).lower() if c.isalpha())

full = {norm(s) for s in ['Fuqing Yang', 'Fu-Qing Yang', 'Fu Qing Yang', 'Yang Fuqing', '杨芙清']}
initials = {norm(s) for s in ['F. Q. Yang', 'F. Yang', 'Yang F. Q.', 'Yang F.']}
rows, coverage = [], []
with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as con:
    for year, page, n, total, captured, blob in con.execute('select year,page,n,count,fetched_at,body from pages order by year,page'):
        raw = zlib.decompress(blob)
        value = json.loads(raw)
        works = value.get('results', []) if isinstance(value, dict) else value
        assert isinstance(works, list)
        coverage.append({'year': year, 'page': page, 'reported_rows': n, 'actual_rows': len(works), 'reported_total': total, 'captured_at': captured})
        hits = []
        for work in works:
            matches = []
            for author in work.get('authorships') or []:
                names = [author.get('raw_author_name'), (author.get('author') or {}).get('display_name')]
                for name in names:
                    if not isinstance(name, str):
                        continue
                    label = 'full_name_discovery' if norm(name) in full else ('initials_only_discovery' if year in (2025, 2026) and norm(name) in initials else None)
                    if label:
                        matches.append({'literal_name': name, 'kind': label, 'authorship': author})
            if matches:
                hits.append({'work': work, 'name_matches': matches})
        if hits:
            sha = hashlib.sha256(raw).hexdigest()
            artifact = out / ('institution-original-page-' + sha + '.json.gz')
            artifact.write_bytes(gzip.compress(raw, mtime=0))
            rows.append({'year': year, 'page': page, 'page_original': str(artifact), 'uncompressed_original_sha256': sha, 'hits': hits})
after = source.stat()
assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
bundle = {'source': str(source), 'source_size': before.st_size, 'source_mtime_ns': before.st_mtime_ns,
          'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], 'coverage': coverage, 'matching_pages': rows,
          'notice': 'Finite name discovery only. Initials do not identify the PI. Institution-wide capture coverage is not global completeness, and source matches do not authorize attribution, school/appointment or absence decisions.', 'canonical_writes': []}
target.write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
summary = {'path': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'pages_read': len(coverage),
           'full_name_work_ids': sorted({h['work']['id'] for r in rows for h in r['hits'] if any(a['kind'] == 'full_name_discovery' for a in h['name_matches'])}),
           'initials_only_work_ids': sorted({h['work']['id'] for r in rows for h in r['hits'] if all(a['kind'] == 'initials_only_discovery' for a in h['name_matches'])}),
           'source_stable': True}
(out / 'institution-work-receipt.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)

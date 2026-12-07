"""Retain finite-name discovery matches without requiring a DBLP person record."""
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
P = bootstrap.P
import dblp_dump_persons as D  # noqa: E402

out = P.SCRATCH / 'first40-stage05-20261203/pku-fuqing-source-1207'
target = out / 'publication-variant-matches.json.gz'
assert not target.exists()
queries = ['Fuqing Yang', 'Fu-Qing Yang', 'Fu Qing Yang', 'Yang Fuqing', '杨芙清']
query_names = {D.base(name) for name in queries}

def signature(path):
    stat = path.stat()
    return {'bytes': stat.st_size, 'modified_ns': stat.st_mtime_ns}

before = signature(P.DBLP_DUMP_XML)
matches = []
count = 0
for typ, key, body in D.records():
    if typ in ('www', 'data'):
        continue
    count += 1
    authors = [D.text(value) for _, value in D.AUTH.findall(body)]
    hit = [name for name in authors if D.base(name) in query_names]
    if not hit:
        continue
    year = D.YEAR.search(body)
    title = D.TITLE.search(body)
    matches.append({'key': key, 'type': typ, 'year': int(year[1]) if year else None,
                    'title': D.text(title[1]) if title else None, 'authors': authors,
                    'matched_names': hit, 'dois': D.DOI.findall(body),
                    'raw_record_xml': body, 'sha256': hashlib.sha256(body.encode()).hexdigest()})
assert signature(P.DBLP_DUMP_XML) == before
bundle = {'queries': queries, 'dump': str(P.DBLP_DUMP_XML), 'dump_signature': before,
          'publication_records_scanned': count, 'matches': matches,
          'notice': 'Discovery only, including potentially unassigned namesakes. No attribution, alias, absence, calendar, or canonical write.'}
target.write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
receipt = {'finished_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
           'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
           'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'output': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
           'publication_records_scanned': count, 'matches': len(matches), 'dump_stable': True,
           'current_window': [{k: row[k] for k in ('key', 'year', 'title', 'matched_names')} for row in matches
                              if isinstance(row['year'], int) and 2016 <= row['year'] <= 2026],
           'canonical_writes': []}
(out / 'publication-variant-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(receipt, ensure_ascii=False, indent=2), flush=True)

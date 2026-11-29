"""Inventory original-byte integrity in explicitly supplied saved capture stores.

Run with python -I. This reads metadata and hashes bytes; it does not decode source
text, change stored responses, accept evidence, or fetch anything.
"""
import argparse
import hashlib
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--store', action='append', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
assert not a.out.exists()
report = {'stores': [], 'invalid': [], 'read_only': True}
for path in a.store:
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as c:
        c.row_factory = sqlite3.Row
        tables = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
        counts = {}
        for table in ('captures', 'live'):
            if table not in tables:
                continue
            cols = {r[1] for r in c.execute(f'pragma table_info({table})')}
            payload = 'raw_zlib' if 'raw_zlib' in cols else 'content'
            if payload not in cols or 'sha256' not in cols:
                continue
            valid = invalid = empty = 0
            for row in c.execute(f'select rowid as original_rowid,* from {table}'):
                row = dict(row)
                raw, expected = row.get(payload), row.get('sha256')
                if raw is None or not expected:
                    empty += 1
                    continue
                try:
                    original = zlib.decompress(raw)
                except zlib.error:
                    original = raw
                actual = hashlib.sha256(original).hexdigest()
                if actual == expected:
                    valid += 1
                else:
                    invalid += 1
                    meta = {k: v for k, v in row.items() if not isinstance(v, bytes)}
                    report['invalid'].append(dict(store=str(path), table=table, metadata=meta,
                                                  payload_column=payload, expected_sha256=expected,
                                                  actual_sha256=actual, stored_blob_sha256=hashlib.sha256(raw).hexdigest()))
            counts[table] = dict(valid=valid, invalid=invalid, no_payload_or_hash=empty)
        report['stores'].append(dict(path=str(path), tables=counts))
a.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
print(json.dumps({'stores': report['stores'], 'invalid_rows': len(report['invalid'])}, indent=2))

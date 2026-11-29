"""Restore ten miscopied cache bodies from their exact saved originals.

Run with python -I. All target metadata and original corrupt bytes survive in a
history table and full SQLite backup. No URL, timestamp or expected SHA changes.
"""
import argparse
import datetime
import hashlib
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
for key in ('inventory', 'source', 'target', 'backup', 'receipt'):
    p.add_argument('--' + key, type=Path, required=True)
a = p.parse_args()
assert not a.receipt.exists() and not a.backup.exists()
report = json.loads(a.inventory.read_text())
assert len(report['invalid']) == 10
fixes = []
with closing(sqlite3.connect(a.source.resolve().as_uri() + '?mode=ro', uri=True)) as src, closing(sqlite3.connect(a.target)) as dst:
    src.row_factory = dst.row_factory = sqlite3.Row
    for bad in report['invalid']:
        assert bad['table'] == 'captures' and bad['payload_column'] == 'content'
        row = dict(dst.execute('select * from captures where id=?', (bad['metadata']['id'],)).fetchone())
        assert row['sha256'] == bad['expected_sha256']
        assert hashlib.sha256(row['content']).hexdigest() == bad['stored_blob_sha256']
        found = []
        for r in src.execute('select rowid,* from captures where sha256=?', (row['sha256'],)):
            r = dict(r)
            original = zlib.decompress(r['raw_zlib'])
            assert hashlib.sha256(original).hexdigest() == row['sha256']
            if (r['capture_url'] == row['capture_url'] and r['page_url'] == row['url']
                    and r['fetched_at'] == row['fetched_at'] and r['http_status'] == row['status']):
                found.append((r, original))
        assert len(found) == 1, row['url']
        r, original = found[0]
        fixes.append((bad, row, r, original))
    with closing(sqlite3.connect(a.backup)) as backup:
        dst.backup(backup)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipts = []
    with dst:
        dst.execute('CREATE TABLE IF NOT EXISTS source_content_repair_history (session TEXT, repaired_at TEXT, capture_id INTEGER, original_metadata TEXT, original_content BLOB, source_store TEXT, source_rowid INTEGER, source_sha256 TEXT, PRIMARY KEY(session,capture_id))')
        for bad, row, source, original in fixes:
            old_meta = {k: v for k, v in row.items() if k != 'content'}
            dst.execute('INSERT INTO source_content_repair_history VALUES(?,?,?,?,?,?,?,?)',
                        ('codex-cambridge-stage3-stage5-1129', now, row['id'], json.dumps(old_meta), row['content'],
                         str(a.source), source['rowid'], row['sha256']))
            dst.execute('UPDATE captures SET content=? WHERE id=?', (zlib.compress(original), row['id']))
            receipts.append(dict(capture_id=row['id'], url=row['url'], capture_url=row['capture_url'],
                                 expected_sha256=row['sha256'], restored_sha256=hashlib.sha256(original).hexdigest(),
                                 prior_stored_blob_sha256=bad['stored_blob_sha256'], source_rowid=source['rowid']))
result = dict(kind='restore_exact_original_bytes_no_metadata_change', session='codex-cambridge-stage3-stage5-1129',
              target=str(a.target), source=str(a.source), backup=str(a.backup), inventory_sha256=hashlib.sha256(a.inventory.read_bytes()).hexdigest(),
              repaired_at=now, restored_rows=receipts)
a.receipt.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
print('Restored', len(receipts), 'exact originals; all prior bytes and metadata retained.')

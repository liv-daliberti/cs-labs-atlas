"""Author retrieval must not refresh prior evidence or admit post-snapshot records."""
import hashlib
import json
import sqlite3
import zlib

from pi_fulltext_affiliation import retain_author_works


def test_author_bibliography_preserves_snapshot_and_holds_new_or_undated_records():
    native, source = sqlite3.connect(':memory:'), sqlite3.connect(':memory:')
    native.execute('create table works (id text primary key, body blob)')
    original = dict(id='W-prior', title='original frozen title', publication_year=2024, created_date='2024-02-01')
    frozen = zlib.compress(json.dumps(original).encode())
    native.execute('insert into works values (?,?)', ('W-prior', frozen))
    records = [dict(original, title='changed live title'),
               dict(id='W-boundary', publication_year=2026, created_date='2026-10-14T12:00:00'),
               dict(id='W-new', publication_year=2026, created_date='2026-10-15'),
               dict(id='W-undated', publication_year=2026),
               dict(id='W-invalid', publication_year=2026, created_date='2026-02-30'),
               dict(id='W-old-publication', publication_year=2015, created_date='2015-01-01')]
    counts = retain_author_works(native, source, records, '2026-10-14')
    assert counts == dict(existing_native_preserved=1, native_cache_added=1, held_post_snapshot_review=1,
                          held_missing_creation_date=2, held_outside_window=1)
    assert {r[0] for r in native.execute('select id from works')} == {'W-prior', 'W-boundary'}
    assert native.execute('select body from works where id=?', ('W-prior',)).fetchone()[0] == frozen
    captured = {r[0]: r for r in source.execute('select id,sha256,body,disposition from records')}
    assert len(captured) == len(records)
    for record in records:
        row = captured[record['id']]
        raw = zlib.decompress(row[2])
        assert json.loads(raw) == record
        assert hashlib.sha256(raw).hexdigest() == row[1]
    retain_author_works(native, source, records, '2026-10-14')
    assert source.execute('select count(*) from records').fetchone()[0] == len(records)
    assert native.execute('select count(*) from works').fetchone()[0] == 2

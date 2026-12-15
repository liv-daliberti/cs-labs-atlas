"""Optional metadata fetching cannot hold back an admitted paper's catalog row."""
import sys
import sqlite3
import pytest

import add_works as A


def test_no_fetch_uses_known_paper_identifiers(monkeypatch, tmp_path):
    row = dict(work='w1', oa='https://openalex.org/W1', title='A paper already admitted to its school',
               doi='10.1234/fixture', year=2021, pis=['Fixture PI'], byline_school=['Fixture PI'])
    monkeypatch.setattr(sys, 'argv', ['add_works.py', 'hit', '--no-fetch'])
    monkeypatch.setattr(A.F, 'lab_papers', lambda *a: {'w1': row})
    monkeypatch.setattr(A.F, 'catalog_state', lambda *a, **k: {})
    monkeypatch.setattr(A.F, 'match_work', lambda *a: None)
    monkeypatch.setattr(A.F, 'is_local', lambda *a: False)
    monkeypatch.setattr(A.F, 'oa_bodies', lambda *a: {})
    monkeypatch.setattr(A.F, 'fetch_oa_bodies', lambda *a: (_ for _ in ()).throw(AssertionError('network fetch')))
    monkeypatch.setattr(A.F, 'arxiv_of', lambda *a: None)
    monkeypatch.setattr(A.F, 'FT', tmp_path / 'obsolete-stores')
    routed = tmp_path / 'schools' / 'hit' / 'store'
    monkeypatch.setattr(A.F.P, 'store', lambda school: routed)
    monkeypatch.setattr(A.F.P, 'FT_LOGS', tmp_path)
    monkeypatch.setattr(A, 'ensure_graph_receipt', lambda *a: False)
    writes = []

    class DB:
        def close(self):
            pass

    monkeypatch.setattr(A.F, 'connect_rw', lambda *a: DB())
    monkeypatch.setattr(A.F, 'write_batches', lambda db, sql, rows: writes.append((sql, rows)) or len(rows))
    A.main()
    work = writes[0][1][0]
    assert work[:4] == ('w1', row['title'], row['doi'], row['year'])
    assert work[-1] == 'queued'
    assert next((routed / 'discovery').rglob('added-works-*.json')).is_file()
    assert not (tmp_path / 'obsolete-stores').exists()


def test_catalog_reads_and_writes_use_the_canonical_school_store(monkeypatch, tmp_path):
    routed = tmp_path / 'schools' / 'fixture' / 'store'
    routed.mkdir(parents=True)
    catalog = routed / 'catalog.sqlite'
    with sqlite3.connect(catalog) as db:
        db.execute('CREATE TABLE works (id TEXT PRIMARY KEY, doi TEXT, status TEXT, title TEXT)')
        db.execute('INSERT INTO works VALUES (?,?,?,?)', ('w1', '10.1/one', 'queued', 'First paper'))
    legacy = tmp_path / 'obsolete-stores'
    monkeypatch.setattr(A.F, 'FT', legacy)
    monkeypatch.setattr(A.F.P, 'store', lambda school: routed)
    checked_stores = []

    def quality(db, store, work, status):
        checked_stores.append(store)
        return status, None

    monkeypatch.setattr(A.F.CQ, 'catalog_status', quality)
    state = A.F.catalog_state('fixture', with_urls=False)
    assert state['status'] == {'w1': 'queued'}
    assert checked_stores == [routed]
    with A.F.connect_rw('fixture') as db:
        A.F.write_batches(db, 'INSERT INTO works VALUES (?,?,?,?)',
                          [('w2', '10.1/two', 'queued', 'Second paper')])
    with sqlite3.connect(catalog) as db:
        assert db.execute('SELECT COUNT(*) FROM works').fetchone()[0] == 2
    assert not legacy.exists()


def test_catalog_schema_errors_are_not_retried_as_lock_contention(monkeypatch, tmp_path):
    monkeypatch.setattr(A.F.time, 'sleep', lambda seconds: pytest.fail('schema errors must fail immediately'))
    with sqlite3.connect(tmp_path / 'catalog.sqlite') as db:
        with pytest.raises(sqlite3.OperationalError, match='no such table'):
            A.F.write_batches(db, 'INSERT INTO missing_table VALUES (?)', [('paper',)])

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


def test_author_collection_resumes_the_unfinished_page_without_admitting_newer_work(tmp_path, monkeypatch, capsys):
    import oa_api
    import pi_fulltext_affiliation as module

    native_path, source_path = tmp_path / 'native.sqlite', tmp_path / 'sources.sqlite'
    con = sqlite3.connect(native_path)
    con.execute('create table works (id text primary key, body blob)')
    con.close()
    monkeypatch.setattr(module.P, 'data', lambda name, school: native_path if name == 'pi-works.sqlite' else tmp_path / 'pis.json')
    monkeypatch.setattr(module, 'db', lambda school: sqlite3.connect(native_path))
    monkeypatch.setattr(module, 'read', lambda path: [dict(oaAuthorIds=['https://openalex.org/A1'], reviewedOpenAlex=[])])
    seen = []
    first = dict(id='W1', publication_year=2026, created_date='2026-01-01')
    newer = dict(id='W2', publication_year=2026, created_date='2026-11-01')
    outcomes = [(dict(results=[first], meta=dict(next_cursor='page-two')), {}), oa_api.Spent('test budget floor'),
                (dict(results=[newer], meta=dict(next_cursor=None)), {})]

    class Client:
        requests = 0
        used = 0
        remaining = 9000

        def __init__(self, **kwargs):
            assert kwargs['floor'] >= 6000

        def get(self, endpoint, params):
            assert endpoint == 'works' and 'select' not in params
            seen.append(params['cursor'])
            result = outcomes.pop(0)
            self.requests += 1
            self.used += 1
            if isinstance(result, Exception):
                raise result
            return result

    monkeypatch.setattr(oa_api, 'Client', Client)
    module.works_before_cutoff('school', '2026-10-14', source_path)
    first_receipt = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert first_receipt['status'] == 'partial' and first_receipt['completed_batches'] == 0
    module.works_before_cutoff('school', '2026-10-14', source_path)
    second_receipt = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert second_receipt['status'] == 'complete' and second_receipt['completed_batches'] == 1
    assert seen == ['*', 'page-two', 'page-two']
    with sqlite3.connect(native_path) as con:
        assert con.execute('select id from works').fetchall() == [('W1',)]
    with sqlite3.connect(source_path) as con:
        assert con.execute('select count(*) from records').fetchone()[0] == 2
        assert con.execute('select disposition from records where id=?', ('W2',)).fetchone()[0] == 'held_post_snapshot_review'


def test_explicit_orcid_query_keeps_the_same_cutoff_and_source_requirements(tmp_path, monkeypatch, capsys):
    import oa_api
    import pi_fulltext_affiliation as module

    native_path = tmp_path / 'native.sqlite'
    with sqlite3.connect(native_path) as con:
        con.execute('create table works (id text primary key, body blob)')
    monkeypatch.setattr(module.P, 'data', lambda name, school: native_path if name == 'pi-works.sqlite' else tmp_path / 'pis.json')
    monkeypatch.setattr(module, 'db', lambda school: sqlite3.connect(native_path))
    monkeypatch.setattr(module, 'read', lambda path: [])

    class Client:
        requests, used, remaining = 0, 0, 9000

        def __init__(self, **kwargs):
            pass

        def get(self, endpoint, params):
            assert params['filter'] == 'author.orcid:0000-0001-2345-678X,publication_year:2016-2026'
            return dict(results=[dict(id='W-before', created_date='2026-10-14', publication_year=2026),
                                 dict(id='W-after', created_date='2026-10-15', publication_year=2026)], meta={}), {}

    monkeypatch.setattr(oa_api, 'Client', Client)
    module.works_before_cutoff('school', '2026-10-14', tmp_path / 'sources.sqlite', ['https://orcid.org/0000-0001-2345-678X'])
    receipt = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert receipt['query_orcids'] == ['0000-0001-2345-678X'] and receipt['completed_batches'] == 1
    with sqlite3.connect(native_path) as con:
        assert con.execute('select id from works').fetchall() == [('W-before',)]
    with sqlite3.connect(tmp_path / 'sources.sqlite') as con:
        assert con.execute('select count(*) from records').fetchone()[0] == 2

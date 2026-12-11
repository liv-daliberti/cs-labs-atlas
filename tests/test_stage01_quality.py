import hashlib
import json
import sqlite3
import zlib

import pytest

import stage01_quality as Q


def test_consistent_flag_does_not_hide_stale_charter_or_skipped_probe():
    cfg = {'hosts': [{'host': 'u.edu', 'use': 'live', 'probe': 'https://u.edu/faculty'}]}
    receipt = {'hosts': [{'host': 'u.edu', 'use': 'none', 'probe': '', 'probe_result': 'skipped', 'consistent': True}]}
    issues = Q.host_findings(cfg, receipt)
    assert {r['issue'] for r in issues} == {'receipt_differs_from_charter', 'live_probe_not_successful'}
    assert {r['field'] for r in issues if 'field' in r} == {'use', 'probe'}


def test_none_host_needs_no_probe():
    cfg = {'hosts': [{'host': 'dblp.org', 'use': 'none'}]}
    assert Q.host_findings(cfg, {'hosts': [{'host': 'dblp.org', 'use': 'none', 'probe_result': 'skipped', 'consistent': True}]}) == []


def test_integrity_checks_raw_bytes_and_observed_year(tmp_path, monkeypatch):
    raw = b'<p>Faculty</p>'
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(capture_url, http_status, sha256, raw_zlib)')
        con.execute('insert into captures values (?,?,?,?)', ('u', 200, sha, zlib.compress(raw)))
    monkeypatch.setattr(Q.P, 'data', lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / 'missing')
    rows = [dict(capture_url='u', sha256=sha, year=2025, observed='20261201')]
    result = Q.inspect_sources('u', rows)
    assert result['verified_sources'] == 1
    assert result['findings'][0]['issue'] == 'row_year_differs_from_observation'
    with sqlite3.connect(db) as con:
        con.execute('update captures set raw_zlib=?', (zlib.compress(b'changed'),))
    assert Q.inspect_sources('u', rows)['verified_sources'] == 0
    assert Q.inspect_sources('u', rows)['findings'][0]['issue'] == 'capture_bytes_or_status_invalid'


def test_batches_are_three_in_order_and_last_school_is_retained(tmp_path, monkeypatch):
    monkeypatch.setattr(Q.S, 'keys', lambda: ['a', 'b', 'c', 'd'])
    monkeypatch.setattr(Q, 'review', lambda key, pos: dict(school=key, position=pos))
    Q.main(['--out', str(tmp_path)])
    assert [r['school'] for r in json.loads((tmp_path / 'batch-01.json').read_text())] == ['a', 'b', 'c']
    assert json.loads((tmp_path / 'batch-02.json').read_text()) == [{'school': 'd', 'position': 4}]


@pytest.mark.parametrize('compress', [False, True])
def test_retained_lab_audit_original_requires_the_exact_receipt_and_valid_bytes(tmp_path, monkeypatch, compress):
    raw = b'<h1>Faculty</h1><p>Ada Able</p>'
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'audit.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(capture_url, status, sha256, content)')
        con.execute('insert into captures values(?,?,?,?)', ('original', 200, sha, zlib.compress(raw) if compress else raw))
    monkeypatch.setattr(Q.P, 'data', lambda name, key: db if name == 'labpage-audit-captures.sqlite' else tmp_path / name)
    row = dict(capture_url='original', sha256=sha)
    assert Q.inspect_sources('u', [row]) == dict(distinct_sources=1, verified_sources=1, findings=[])
    missing = Q.inspect_sources('u', [dict(row, capture_url='different')])
    assert missing['verified_sources'] == 0
    assert missing['findings'][0]['issue'] == 'receipt_not_in_current_capture_stores'
    with sqlite3.connect(db) as con:
        con.execute('update captures set content=?', (zlib.compress(b'changed'),))
    assert Q.inspect_sources('u', [row])['findings'][0]['issue'] == 'capture_bytes_or_status_invalid'


def test_snapshot_checks_institution_ror_and_real_work_presence(tmp_path, monkeypatch):
    con = sqlite3.connect(tmp_path / 'snapshot.sqlite')
    con.execute('create table institutions(id,name,ror,body)')
    con.execute('create table work_inst(inst)')
    con.execute('insert into institutions values(?,?,?,?)', ('https://openalex.org/I9', 'University', 'https://ror.org/x', Q.O.pack({})))
    monkeypatch.setattr(Q.O, 'conn', lambda: (con, '2026-10-14'))
    monkeypatch.setattr(Q.O, 'exts', lambda: [])
    monkeypatch.setattr(Q.S, 'inst', lambda key: 'I9')
    monkeypatch.setattr(Q.S, 'get', lambda key: {'ids': {'ror': 'https://ror.org/x'}})
    result = Q.snapshot_evidence('u')
    assert result['charter_ror_matches']
    assert not result['works_present']
    con.execute('insert into work_inst values(?)', ('I9',))
    assert Q.snapshot_evidence('u')['works_present']
    con.close()


@pytest.mark.parametrize('rendered', [False, True])
def test_catalog_and_rendered_originals_are_checked_by_their_actual_hash(tmp_path, monkeypatch, rendered):
    raw = b'<h1>Faculty Roster</h1><p>Ada Able</p>'
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'source.sqlite'
    with sqlite3.connect(db) as con:
        if rendered:
            con.execute('create table js_render(url,status,dom_sha256,dom_zlib,raw_zlib)')
            con.execute('insert into js_render values(?,?,?,?,?)', ('source', 'ok', sha, zlib.compress(raw), zlib.compress(b'<p>Empty shell</p>')))
        else:
            con.execute('create table captures(url,status,sha256,raw_zlib)')
            con.execute('insert into captures values(?,?,?,?)', ('source', 200, sha, zlib.compress(raw)))
    name = 'school-captures.sqlite' if rendered else 'catalog-captures.sqlite'
    monkeypatch.setattr(Q.P, 'data', lambda n, key: db if n == name else tmp_path / n)
    row = dict(capture_url='source', sha256=sha)
    assert Q.inspect_sources('u', [row]) == dict(distinct_sources=1, verified_sources=1, findings=[])
    assert Q.inspect_sources('u', [dict(row, sha256='wrong')])['verified_sources'] == 0

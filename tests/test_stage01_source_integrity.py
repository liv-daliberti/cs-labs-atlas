import hashlib
import json
import sqlite3
import zlib

import pytest

from listing_rows import archived_capture_problem
import listing_rows as R


@pytest.mark.parametrize('observed,year,half', [('20261201120000', 2025, 'H2'), ('20260101120000', 2026, 'H2'), ('20261301120000', 2026, 'H2')])
def test_wrong_or_invalid_observation_cannot_cover_a_plan_year(observed, year, half):
    raw = b'faculty'
    assert archived_capture_problem(zlib.compress(raw), hashlib.sha256(raw).hexdigest(), observed, year, half)


def test_archived_bytes_are_checked_before_parsing():
    raw = b'faculty'
    sha = hashlib.sha256(raw).hexdigest()
    assert archived_capture_problem(zlib.compress(raw), sha, '20261201120000', 2026, 'H2') is None
    assert 'sha256 mismatch' in archived_capture_problem(zlib.compress(b'changed'), sha, '20261201120000', 2026, 'H2')
    assert archived_capture_problem(None, sha, '20261201120000', 2026, 'H2')
    assert 'decompressed' in archived_capture_problem(b'broken', sha, '20261201120000', 2026, 'H2')


def test_a_saved_first_page_is_partial_and_corrupt_bytes_supply_no_rows(tmp_path, monkeypatch):
    html = '<div>Ada Able Professor</div>'
    raw = html.encode()
    sha = hashlib.sha256(raw).hexdigest()
    cap = 'https://web.archive.org/web/20261201120000id_/https://u.edu/faculty'
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        con.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp)')
        con.execute('insert into plan values(?,?,?,?,?,?,?)', ('Faculty', 'CS', 2026, 'H2', cap, 'ok', None))
        con.execute('insert into captures values(?,?,?,?,?)', (cap, zlib.compress(raw), sha, 'Ada Able Professor', '20261201120000'))
    slot = dict(slot='Faculty', kind='main', format='fixture')
    monkeypatch.setattr(R.S, 'get', lambda key: dict(departments=[dict(code='CS', listings=[slot])]))
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: [slot])
    route = lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name
    monkeypatch.setattr(R.P, 'data', route)
    monkeypatch.setattr(R.P, 'data_w', route)
    monkeypatch.setattr(R.LF, 'parse', lambda *args: ('fixture', [dict(name_listed='Ada Able', titles=['Professor'])]))
    monkeypatch.setattr(R.LF, 'is_paged', lambda html: True)
    for name in ('catalog_listing_coverage', 'washu_catalog_listing_coverage', 'ucla_catalog_listing_coverage',
                 'catalog_person_rows', 'washu_bulletin_person_rows', 'ucla_catalog_person_rows', 'vt_paired_directory_rows'):
        monkeypatch.setattr(R, name, lambda *args: [])
    trial = tmp_path / 'trial'
    R.main('u', out_dir=trial)
    assert not (tmp_path / 'rows.json').exists()
    assert len(json.loads((trial / 'rows.json').read_text())) == 1
    assert json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2'].startswith('partial:')
    with sqlite3.connect(db) as con:
        con.execute('update captures set raw_zlib=?', (zlib.compress(b'changed'),))
    R.main('u', out_dir=trial)
    assert json.loads((trial / 'rows.json').read_text()) == []
    assert 'sha256 mismatch' in json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2']

import hashlib
import json
import sqlite3
import zlib

import pytest

from listing_rows import archived_capture_problem, quote_of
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


@pytest.mark.parametrize('name,shown,title', [('Ada Able', 'Ada Able', 'Professor'), ('曹家浩', '曹 家浩', '助理研究员')])
def test_a_saved_first_page_is_partial_and_corrupt_bytes_supply_no_rows(tmp_path, monkeypatch, name, shown, title):
    html = f'<div>{shown} {title}</div>'
    raw = html.encode()
    sha = hashlib.sha256(raw).hexdigest()
    cap = 'https://web.archive.org/web/20261201120000id_/https://u.edu/faculty'
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        con.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp)')
        con.execute('insert into plan values(?,?,?,?,?,?,?)', ('Faculty', 'CS', 2026, 'H2', cap, 'ok', None))
        con.execute('insert into captures values(?,?,?,?,?)', (cap, zlib.compress(raw), sha, f'{shown} {title}', '20261201120000'))
    slot = dict(slot='Faculty', kind='main', format='fixture')
    monkeypatch.setattr(R.S, 'get', lambda key: dict(departments=[dict(code='CS', listings=[slot])]))
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: [slot])
    route = lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name
    monkeypatch.setattr(R.P, 'data', route)
    monkeypatch.setattr(R.P, 'data_w', route)
    monkeypatch.setattr(R.LF, 'parse', lambda *args: ('fixture', [dict(name_listed=name, quote_name=shown, titles=[title])]))
    monkeypatch.setattr(R.LF, 'is_paged', lambda html: True)
    for name in ('catalog_listing_coverage', 'washu_catalog_listing_coverage', 'ucla_catalog_listing_coverage',
                 'catalog_person_rows', 'washu_bulletin_person_rows', 'ucla_catalog_person_rows', 'vt_paired_directory_rows'):
        monkeypatch.setattr(R, name, lambda *args: [])
    trial = tmp_path / 'trial'
    R.main('u', out_dir=trial)
    assert not (tmp_path / 'rows.json').exists()
    assert len(json.loads((trial / 'rows.json').read_text())) == 1
    assert json.loads((trial / 'rows.json').read_text())[0]['quote_name'] == shown
    assert json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2'].startswith('partial:')
    monkeypatch.setattr(R.LF, 'is_paged', lambda html: False)
    monkeypatch.setattr(R.LF, 'parse', lambda *args: ('fixture', [dict(name_listed=name, quote_name=shown, titles=['Unprinted rank'])]))
    R.main('u', out_dir=trial)
    assert json.loads((trial / 'rows.json').read_text()) == []
    assert 'complete source quotes' in json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2']
    with sqlite3.connect(db) as con:
        con.execute('update captures set raw_zlib=?', (zlib.compress(b'changed'),))
    R.main('u', out_dir=trial)
    assert json.loads((trial / 'rows.json').read_text()) == []
    assert 'sha256 mismatch' in json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2']


def test_quote_retains_a_preceding_role_without_including_contact_details():
    entry = dict(name_listed='曹家浩', quote_name='曹 家浩', titles=['助理研究员'], quote_parts=['曹 家浩', '助理研究员'])
    assert quote_of('助理研究员： contact@example.edu 曹 家浩', entry) == '曹 家浩 [...] 助理研究员'


def test_quote_cannot_support_a_title_absent_from_the_source():
    assert quote_of('Ada Able Staff', dict(name_listed='Ada Able', titles=['Professor'])) is None


def test_navigation_copy_of_a_name_does_not_silently_drop_the_title():
    flat = 'Ada Able ' + 'navigation ' * 100 + 'Ada Able Associate Professor'
    quote = quote_of(flat, dict(name_listed='Ada Able', titles=['Associate Professor']))
    assert quote == 'Ada Able Associate Professor'


def test_quote_does_not_borrow_a_distant_other_persons_title():
    flat = 'Ada Able Staff ' + 'navigation ' * 100 + 'Bob Baker Professor'
    assert quote_of(flat, dict(name_listed='Ada Able', titles=['Professor'])) is None

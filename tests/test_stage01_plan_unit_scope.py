import hashlib
import json
import sqlite3
import zlib

import listing_rows as R


def test_retained_discovery_plan_cannot_add_an_unchartered_department(tmp_path, monkeypatch):
    db = tmp_path / 'sources.sqlite'
    raw = b'<p>Ada Able Professor</p>'
    cap = 'https://web.archive.org/web/20260101000000id_/https://u.edu/faculty'
    with sqlite3.connect(db) as con:
        con.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        con.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp)')
        con.execute('insert into captures values(?,?,?,?,?)',
                    (cap,zlib.compress(raw),hashlib.sha256(raw).hexdigest(),'Ada Able Professor','20260101000000'))
        con.executemany('insert into plan values(?,?,?,?,?,?,?)', [
            ('Faculty','CS',2026,'H1',cap,'ok',None),
            ('Old discovery','University catalog',2026,'H1',cap,'ok',None)])
    slot = dict(slot='Faculty', kind='main', url='https://u.edu/faculty')
    cfg = dict(departments=[dict(code='CS',listings=[slot])])
    monkeypatch.setattr(R.S, 'get', lambda key: cfg)
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: [slot])
    monkeypatch.setattr(R.P, 'data', lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name)
    monkeypatch.setattr(R.LF, 'parse', lambda *a: ('fixture',[dict(name_listed='Ada Able',titles=['Professor'])]))
    monkeypatch.setattr(R, 'live_listing_rows', lambda *a, **kw: ([],{},[]))
    for name in ['catalog_listing_coverage','washu_catalog_listing_coverage','ucla_catalog_listing_coverage',
                 'catalog_person_rows','washu_bulletin_person_rows','ucla_catalog_person_rows','vt_paired_directory_rows']:
        monkeypatch.setattr(R, name, lambda *a: [])
    out = tmp_path / 'trial'
    R.main('fixture', out_dir=out)
    rows = json.loads((out/'rows.json').read_text())
    coverage = json.loads((out/'coverage.json').read_text())
    assert [r['dept'] for r in rows] == ['CS']
    assert coverage == {'CS': {'2026': {'Faculty H1': 'ok'}}}

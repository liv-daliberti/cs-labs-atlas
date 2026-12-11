import gzip
import hashlib
import json
import sqlite3
import zlib

import pytest

import listing_rows as R


@pytest.mark.parametrize('codec,content_type', [('utf-8', 'text/html; charset=gb2312'),
                                              ('gb18030', 'text/html; charset=gb2312'),
                                              ('utf-16', 'text/html')])
def test_source_quote_text_uses_the_actual_decoded_original(codec, content_type):
    html = '<p>曹家浩 助理研究员</p>'
    archived = zlib.compress(gzip.compress(html.encode(codec)))
    decoded, flat = R.archived_source_text(archived, content_type)
    assert decoded == html
    assert flat == '曹家浩 助理研究员'


@pytest.mark.parametrize('raw_title,cached_text,expected', [('Professor', '', 1),
                                                         ('Staff', 'Ada Able Professor', 0)])
def test_stale_or_forged_cached_text_cannot_replace_the_source(tmp_path, monkeypatch, raw_title, cached_text, expected):
    cap = 'https://web.archive.org/web/20261201120000id_/https://u.edu/faculty'
    raw = f'<p>Ada Able {raw_title}</p>'.encode()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        c.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp,content_type)')
        c.execute('insert into plan values(?,?,?,?,?,?,?)', ('Faculty', 'CS', 2026, 'H2', cap, 'ok', None))
        c.execute('insert into captures values(?,?,?,?,?,?)',
                  (cap, zlib.compress(raw), hashlib.sha256(raw).hexdigest(), cached_text, '20261201120000', 'text/html'))
    slot = dict(slot='Faculty', kind='main', url='u.edu/faculty')
    monkeypatch.setattr(R.S, 'get', lambda key: dict(departments=[dict(code='CS', listings=[slot])]))
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: [slot])
    monkeypatch.setattr(R.P, 'data', lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name)
    monkeypatch.setattr(R.LF, 'parse', lambda *a: ('fixture', [dict(name_listed='Ada Able', titles=['Professor'])]))
    monkeypatch.setattr(R, 'live_listing_rows', lambda *a, **k: ([], {}, []))
    for name in ('catalog_listing_coverage', 'washu_catalog_listing_coverage', 'ucla_catalog_listing_coverage',
                 'catalog_person_rows', 'washu_bulletin_person_rows', 'ucla_catalog_person_rows', 'vt_paired_directory_rows'):
        monkeypatch.setattr(R, name, lambda *a: [])
    trial = tmp_path / 'review'
    R.main('fixture', out_dir=trial)
    assert len(json.loads((trial / 'rows.json').read_text())) == expected
    status = json.loads((trial / 'coverage.json').read_text())['CS']['2026']['Faculty H2']
    assert status == 'ok' if expected else status.startswith('unusable:')

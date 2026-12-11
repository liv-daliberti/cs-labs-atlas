"""Full roster coverage requires a source quote for every parsed entry."""
import hashlib
import json
import sqlite3
import zlib

import pytest

import listing_rows as R


@pytest.mark.parametrize('paged', [False, True])
@pytest.mark.parametrize('all_quoted', [False, True])
def test_missing_person_quote_keeps_roster_partial_even_with_every_page(tmp_path, monkeypatch, paged, all_quoted):
    urls = ['https://u.edu/faculty'] + (['https://u.edu/faculty?page=1'] if paged else [])
    stamp = '20261201120000'
    caps = [f'https://web.archive.org/web/{stamp}id_/{url}' for url in urls]
    htmls = ['<p>Ada Able Professor</p><p>Bob Baker Staff</p>']
    if all_quoted:
        htmls[0] = htmls[0].replace('Bob Baker Staff', 'Bob Baker Professor')
    if paged:
        htmls[0] += '<ul class="pager"><a href="?page=1">2</a></ul>'
        htmls.append('<p>Carol Carter Professor</p><ul class="pager"><a href="/faculty">1</a></ul>')
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        c.execute('create table plan_pages(slot,year,half,page,capture_url)')
        c.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp)')
        c.execute('insert into plan values(?,?,?,?,?,?,?)', ('Faculty', 'CS', 2026, 'H2', caps[0], 'ok', None))
        for i, (cap, html) in enumerate(zip(caps, htmls)):
            raw = html.encode()
            c.execute('insert into captures values(?,?,?,?,?)', (cap, zlib.compress(raw), hashlib.sha256(raw).hexdigest(), '', stamp))
            if i:
                c.execute('insert into plan_pages values(?,?,?,?,?)', ('Faculty', 2026, 'H2', i, cap))
    slot = dict(slot='Faculty', kind='main', url=urls[0])
    monkeypatch.setattr(R.S, 'get', lambda key: dict(departments=[dict(code='CS', listings=[slot])]))
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: [slot])
    monkeypatch.setattr(R.P, 'data', lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name)

    def parse(html, *args):
        names = ['Ada Able', 'Bob Baker'] if 'Ada Able' in html else ['Carol Carter']
        return 'fixture', [dict(name_listed=name, titles=['Professor']) for name in names]

    monkeypatch.setattr(R.LF, 'parse', parse)
    monkeypatch.setattr(R, 'live_listing_rows', lambda *a, **k: ([], {}, []))
    monkeypatch.setattr(R, 'profile_evidence_rows', lambda *a, **k: ([], [], {}))
    monkeypatch.setattr(R, 'dated_evidence', lambda *a, **k: ([], [], {}))
    for name in ('catalog_listing_coverage', 'washu_catalog_listing_coverage', 'ucla_catalog_listing_coverage',
                 'catalog_person_rows', 'washu_bulletin_person_rows', 'ucla_catalog_person_rows', 'vt_paired_directory_rows'):
        monkeypatch.setattr(R, name, lambda *a: [])
    out = tmp_path / 'trial'
    R.main('fixture', out_dir=out)
    status = json.loads((out / 'coverage.json').read_text())['CS']['2026']['Faculty H2']
    rows = json.loads((out / 'rows.json').read_text())
    if all_quoted:
        assert status == 'ok'
        assert {r['name_listed'] for r in rows} == {'Ada Able', 'Bob Baker'} | ({'Carol Carter'} if paged else set())
    else:
        assert status == 'partial: complete source quotes for 1 of 2 parsed entries'
        assert {r['name_listed'] for r in rows} == {'Ada Able'} | ({'Carol Carter'} if paged else set())

import hashlib
import json
import sqlite3
import zlib

import pytest

import listing_rows as R


def replay(tmp_path, monkeypatch, *, companion=True, corrupt=False, wrong_quote=False,
           third=False, group=True, half='H2', year=2026, plan_pages=False, era='20261231'):
    first = 'https://u.edu/faculty'
    second = first + '?page=1'
    stamp = '20261201120000'
    cap1 = f'https://web.archive.org/web/{stamp}id_/{first}'
    stamp2 = f'{year}1201120000' if half == 'H2' else f'{year}0101120000'
    cap2 = f'https://web.archive.org/web/{stamp2}id_/{second}'
    html1 = '<div>Ada Able Professor</div><ul class="pager"><a href="?page=1">2</a></ul>'
    html2 = '<div>Bob Baker Professor</div><ul class="pager"><a href="/faculty">1</a></ul>'
    if third:
        html2 += '<ul class="pager"><a href="?page=2">3</a></ul>'
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table plan(slot,dept,year,half,capture_url,status,reason)')
        c.execute('create table captures(capture_url,raw_zlib,sha256,text,wayback_timestamp)')
        c.execute('create table plan_pages(slot,year,half,page,capture_url)')
        c.execute('insert into plan values(?,?,?,?,?,?,?)', ('Faculty', 'CS', 2026, 'H2', cap1, 'ok', None))
        captures = [(cap1, html1, stamp)]
        if companion:
            if plan_pages:
                c.execute('insert into plan_pages values(?,?,?,?,?)', ('Faculty', year, half, 1, cap2))
            else:
                c.execute('insert into plan values(?,?,?,?,?,?,?)', ('Page two', 'CS', year, half, cap2, 'ok', None))
            captures.append((cap2, html2, stamp2))
        for cap, html, observed in captures:
            body = html.encode()
            sha = hashlib.sha256(body).hexdigest()
            c.execute('insert into captures values(?,?,?,?,?)',
                      (cap, zlib.compress(b'corrupt' if cap == cap2 and corrupt else body), sha,
                       R.BeautifulSoup(html, 'html.parser').get_text(' ', strip=True), observed))
    slots = [dict(slot='Faculty', kind='main', url=first), dict(slot='Page two', kind='main', url=second)]
    groups = [dict(name='Both pages', slots=['Faculty', 'Page two'], **{'from': '20260101', 'to': era})] if group else []
    cfg = dict(departments=[dict(code='CS', listings=slots, listing_groups=groups)])
    monkeypatch.setattr(R.S, 'get', lambda key: cfg)
    monkeypatch.setattr(R.S, 'listing_slots', lambda key: slots)
    route = lambda name, key: db if name == 'listings-captures.sqlite' else tmp_path / name
    monkeypatch.setattr(R.P, 'data', route)
    monkeypatch.setattr(R.P, 'data_w', route)

    def parse(html, *args):
        name = 'Ada Able' if 'Ada Able' in html else 'Bob Baker'
        title = 'Unprinted title' if wrong_quote and name == 'Bob Baker' else 'Professor'
        return 'fixture', [dict(name_listed=name, titles=[title])]

    monkeypatch.setattr(R.LF, 'parse', parse)
    monkeypatch.setattr(R, 'live_listing_rows', lambda *a, **k: ([], {}, []))
    for name in ('catalog_listing_coverage', 'washu_catalog_listing_coverage', 'ucla_catalog_listing_coverage',
                 'catalog_person_rows', 'washu_bulletin_person_rows', 'ucla_catalog_person_rows', 'vt_paired_directory_rows'):
        monkeypatch.setattr(R, name, lambda *args: [])
    out = tmp_path / 'review'
    R.main('fixture', out_dir=out)
    return json.loads((out / 'coverage.json').read_text())['CS']['2026']


def test_declared_saved_group_closes_both_linked_pages(tmp_path, monkeypatch):
    coverage = replay(tmp_path, monkeypatch)
    assert coverage == {'Faculty H2': 'ok', 'Page two H2': 'ok'}


@pytest.mark.parametrize('options', [dict(companion=False), dict(corrupt=True), dict(wrong_quote=True),
                                    dict(third=True), dict(group=False), dict(half='H1'), dict(year=2025),
                                    dict(era='20260630')])
def test_group_cannot_hide_missing_invalid_unrelated_or_wrong_date_pages(tmp_path, monkeypatch, options):
    coverage = replay(tmp_path, monkeypatch, **options)
    assert coverage['Faculty H2'].startswith('partial:')


def test_plan_pages_also_require_every_link_in_the_saved_continuation(tmp_path, monkeypatch):
    coverage = replay(tmp_path, monkeypatch, plan_pages=True, third=True)
    assert coverage['Faculty H2'].startswith('partial:')


def test_complete_plan_pages_pass_without_a_named_group(tmp_path, monkeypatch):
    assert replay(tmp_path, monkeypatch, plan_pages=True, group=False)['Faculty H2'] == 'ok'


def test_reviewed_aliases_apply_only_to_the_actual_slot_era():
    specs = [dict(url='u.edu/faculty?page=1', **{'from': '20260101', 'to': '20261231'}),
             dict(url='u.edu/old-page-two', **{'from': '20200101', 'to': '20201231'}),
             dict(url='u.edu/faculty-page-two', **{'from': '20260101', 'to': '20261231'})]
    p = R.archived_page_proof('', 'http://www.u.edu:80/faculty?page=1', specs, '20261201120000')
    assert R.roster_page_url('https://u.edu/faculty-page-two') in p['available']
    assert R.roster_page_url('https://u.edu/old-page-two') not in p['available']
    p = R.archived_page_proof('', 'https://u.edu/unreviewed', specs, '20261201120000')
    assert p['available'] == {R.roster_page_url('https://u.edu/unreviewed')}
    assert R.roster_page_url('https://u.edu/faculty?area=AI&page=1') != R.roster_page_url('https://u.edu/faculty?page=1')

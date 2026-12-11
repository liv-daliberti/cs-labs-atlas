import hashlib
import json
import sqlite3
import types
import zlib

import pytest

import listing_formats as F
import listing_rows as R


def index(year=2023):
    return (f'{year} POSTECH FACULTY DIRECTORY AND RESEARCH PROFILES\n'
            'Research achievements: another person mentions Computer Science & Engineering.\n'
            'CRITERIA 학과별 교수\n컴퓨터공학과\nComputer Science & Engineering\n'
            '192 곽 수 하 Kwak, Suha\n193 김 동 우 Dongwoo Kim\n'
            '화학공학과\nChemical Engineering\n208 다른 사람 Other Person\n')


def test_complete_bilingual_department_index_keeps_printed_spellings_and_no_individual_rank():
    rows = F.postech_cse_directory_index(index(), 2023)
    assert [r['name_listed'] for r in rows] == ['Kwak, Suha', 'Dongwoo Kim']
    assert rows[0]['korean_name'] == '곽수하'
    assert rows[0]['titles'] == ['학과별 교수']
    assert 'Other Person' not in str(rows)
    with pytest.raises(ValueError, match='edition year'):
        F.postech_cse_directory_index(index(), 2024)
    with pytest.raises(ValueError, match='boundaries'):
        F.postech_cse_directory_index(index().replace('Chemical Engineering', 'truncated'), 2023)


def test_korean_index_can_repeat_page_furniture_and_never_imports_research_mentions():
    text = ('2025 POSTECH FACULTY DIRECTORY AND RESEARCH PROFILES\n'
            '180 가 짜 명 컴퓨터공학과\nCRITERIA 성(姓),성명 가나다 순\n'
            '188 곽 수 하 컴퓨터공학과\n89 다 른 명 물리학과\n'
            'CRITERIA 성(姓),성명 가나다 순\n189 김 동 우 컴퓨터공학과\nContact Points\n')
    rows = F.postech_cse_directory_index(text, 2025)
    assert [r['name_listed'] for r in rows] == ['곽수하', '김동우']
    assert rows[0]['quote_name'] == '곽 수 하' and rows[0]['titles'] == []
    assert rows[0]['quote'] == '188 곽 수 하 컴퓨터공학과'


def test_ai_active_category_binds_actual_cards_without_the_example_modal():
    html = ('<div class="tabmenu"><li><a>전임교수</a></li><li class="active"><a>겸임교수</a></li></div>'
            '<div class="example-modal"><strong class="name">Example Name</strong></div>'
            '<div class="list-txt"><strong class="name">김동우<img class="homepage_class" href="https://example.edu/lab"/></strong></div>')
    row, = F.postech_ai_faculty(html)
    assert row['name_listed'] == '김동우' and row['titles'] == ['겸임교수']
    _, flat = R.archived_source_text(zlib.compress(html.encode()), 'text/html')
    assert R.quote_of(flat, row) == '김동우 [...] 겸임교수'
    assert F.postech_ai_faculty(html.replace('class="active"', '')) == []


@pytest.fixture
def annual_source(tmp_path, monkeypatch):
    raw = b'%PDF-fixture-original'
    sha = hashlib.sha256(raw).hexdigest()
    entries = F.postech_cse_directory_index(index(), 2023)
    record = dict(dept='CSE', year=2023, url='https://home.postech.ac.kr/directory.pdf', sha256=sha,
                  fetched_at='2026-12-11T01:00:00', source_type='official_annual_faculty_directory', expected_entries=2,
                  entries_sha256=hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True).encode()).hexdigest())
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(dict(school='postech', sources=[record])))
    db = tmp_path / 'sources.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table live(url,status,sha256,raw_zlib,content_type,fetched_at)')
        con.execute('insert into live values(?,?,?,?,?,?)', (record['url'],200,sha,zlib.compress(raw),'application/pdf',record['fetched_at']))
    monkeypatch.setattr(R.P, 'reviewed_path', lambda *a, **k: manifest)
    monkeypatch.setattr(R.P, 'data', lambda *a, **k: db)
    monkeypatch.setattr(R.subprocess, 'run', lambda *a, **k: types.SimpleNamespace(stdout=index()))
    monkeypatch.setattr(R, '_POSTECH_DIRECTORIES', {})
    return manifest, db


def test_annual_source_retains_printed_year_and_actual_fetch_date_without_backdating(annual_source):
    assert R.catalog_listing_coverage('postech') == [('CSE',2023,'official faculty directory 2023','ok')]
    rows = R.catalog_person_rows('postech')
    assert len(rows) == 2 and {r['year'] for r in rows} == {2023}
    assert all(r['observed'] == '2023' and r['fetched_at'].startswith('2026-12-11') and r['rank'] == 'other' for r in rows)
    assert rows[0]['name'] == 'Suha Kwak'


@pytest.mark.parametrize('change,match', [('bytes','original bytes'), ('count','entry review'), ('year','edition year')])
def test_partial_corrupt_or_misdated_directory_cannot_close_a_year(annual_source, change, match):
    manifest, db = annual_source
    doc = json.loads(manifest.read_text())
    if change == 'bytes':
        with sqlite3.connect(db) as con:
            con.execute('update live set raw_zlib=?',(zlib.compress(b'%PDF-changed'),))
    elif change == 'count':
        doc['sources'][0]['expected_entries'] = 1
    else:
        doc['sources'][0]['year'] = 2024
    manifest.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match=match):
        R.catalog_listing_coverage('postech')

import hashlib
import json
import sqlite3
import zlib

import pytest

import listing_rows as R
import stage01_quality as Q


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    raw = b'<h1>General Catalog 2016-2018</h1><h2>Professors</h2><p>Ada Able</p><p>Bob Baker Lecturer</p>'
    sha = hashlib.sha256(raw).hexdigest()
    url = 'https://u.edu/catalog.html'
    db = tmp_path / 'school-captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table live(url,fetched_at,status,sha256,content_type,raw_zlib)')
        con.execute('insert into live values(?,?,?,?,?,?)',
                    (url,'2026-12-11T03:21:16',200,sha,'text/html',zlib.compress(raw)))
    manifest = tmp_path / 'dated-evidence.json'
    source = dict(dept='CS', slot='Catalog faculty', source_kind='catalog_faculty_list',
                  url=url, sha256=sha, fetched_at='2026-12-11T03:21:16',
                  evidence_date=dict(year=2016,academic_year='2016-2018'),
                  date_text='General Catalog 2016-2018', complete=True, expected_entries=1,
                  entries=[dict(name='Ada Able',title='Professors',quote_parts=['Ada Able','Professors'])])
    manifest.write_text(json.dumps(dict(sources=[source])))
    cfg = dict(window=[2016,2026],departments=[dict(code='CS',listings=[])])
    monkeypatch.setattr(R.P, 'data', lambda name, *a, **kw: db if name == 'school-captures.sqlite' else tmp_path/name)
    monkeypatch.setattr(R.P, 'reviewed_path', lambda name, *a, **kw: manifest if name == 'dated-evidence.json' else tmp_path/name)
    monkeypatch.setattr(R.S, 'get', lambda key: cfg)
    return manifest, db, source, cfg


def rows(catalog):
    _, _, _, cfg = catalog
    return R.dated_evidence('fixture',cfg,{}, {'CS': __import__('re').compile('.')})


def change_source(catalog, **changes):
    path, _, source, _ = catalog
    path.write_text(json.dumps(dict(sources=[dict(source,**changes)])))


def test_literal_excerpts_support_only_the_printed_edition_halves(catalog):
    result, coverage, _ = rows(catalog)
    assert [(r['year'],r['half']) for r in result] == [(2016,'H2'),(2017,'H1'),(2017,'H2'),(2018,'H1')]
    assert all(r['quote'] == 'Ada Able [...] Professors' for r in result)
    assert all(r['fetched_at'].startswith('2026-12-11') for r in result)
    assert all(record[3] == 'ok' for record in coverage)
    assert Q.inspect_sources('fixture',result)['findings'] == []


@pytest.mark.parametrize('entry', [
    dict(name='Ada Able',title='Professors',quote_parts=['Professors','Ada Able']),
    dict(name='Ada Able',title='Unprinted role',quote_parts=['Ada Able','Unprinted role']),
    dict(name='Ada Able',quote_parts=['Ada Able','']),
    dict(name='Ada Able',quote_parts=['Ada Able'],quote='Ada Able'),
    dict(name='Ada Able',title='Professors',quote='Ada Able'),
])
def test_missing_unbound_or_nonliteral_excerpts_do_not_support_a_roster(catalog, entry):
    change_source(catalog,entries=[entry])
    with pytest.raises(ValueError,match='quote_parts|not verbatim'):
        rows(catalog)


@pytest.mark.parametrize('year,edition,date_text', [
    (2016,'2016-2026','General Catalog 2016-2018'),
    (2016,'2017-2018','General Catalog 2016-2018'),
    (2020,'2016-2018','General Catalog 2016-2018'),
    (2016,'2016-2018','2016'),
])
def test_an_edition_label_cannot_backfill_a_different_or_unprinted_window(catalog, year, edition, date_text):
    change_source(catalog,evidence_date=dict(year=year,academic_year=edition),date_text=date_text)
    with pytest.raises(ValueError,match='academic_year'):
        rows(catalog)


def test_edition_does_not_emit_years_outside_the_school_window(catalog):
    catalog[3]['window'] = [2016,2017]
    assert [(r['year'],r['half']) for r in rows(catalog)[0]] == [(2016,'H2'),(2017,'H1'),(2017,'H2')]


def test_metadata_alone_or_an_unsupported_half_cannot_exempt_a_year_mismatch(catalog):
    result, _, _ = rows(catalog)
    wrong_half = dict(result[-1],half='H2')
    assert any(f['issue'] == 'row_year_differs_from_observation' for f in Q.inspect_sources('fixture',[wrong_half])['findings'])
    catalog[0].unlink()
    assert sum(f['issue'] == 'row_year_differs_from_observation' for f in Q.inspect_sources('fixture',result)['findings']) == 3


def test_corrupt_original_cannot_be_hidden_by_a_valid_edition_label(catalog):
    result, _, _ = rows(catalog)
    with sqlite3.connect(catalog[1]) as con:
        con.execute('update live set raw_zlib=?',(zlib.compress(b'<p>changed</p>'),))
    issues={f['issue'] for f in Q.inspect_sources('fixture',result)['findings']}
    assert {'capture_bytes_or_status_invalid','row_year_differs_from_observation'} <= issues

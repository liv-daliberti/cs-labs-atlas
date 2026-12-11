"""A codec choice must be reviewed and must keep the original evidence intact."""
import hashlib
import json
import re
import sqlite3
import zlib

import pytest

import listing_rows as R
import profile_evidence as PE
import stage01_quality as Q


@pytest.fixture
def legacy(tmp_path, monkeypatch):
    raw = ('<html><p>Faculty 2019-2020</p><p>Juan González, Professor</p>'
           '<p>Amélie Marian, Associate Professor</p></html>').encode('windows-1252')
    url = 'https://u.edu/catalog/2019/faculty'
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'source.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table live(url,fetched_at,status,sha256,raw_zlib,content_type,text)')
        c.execute('insert into live values(?,?,?,?,?,?,?)',
                  (url, '2026-12-11T12:00:00', 200, sha, zlib.compress(raw), 'text/html', 'Wrong cached extraction'))
    source = dict(dept='CS', slot='Faculty', source_kind='catalog_faculty_membership',
                  url=url, sha256=sha, fetched_at='2026-12-11T12:00:00',
                  evidence_date=dict(year=2019, academic_year='2019-2020'), date_text='2019-2020',
                  source_encoding='windows-1252', complete=True, expected_entries=2,
                  entries=[dict(name='Juan González', title='Professor', quote_parts=['Juan González', 'Professor']),
                           dict(name='Amélie Marian', title='Associate Professor',
                                quote_parts=['Amélie Marian', 'Associate Professor'])])
    manifest = tmp_path / 'dated-evidence.json'
    manifest.write_text(json.dumps(dict(sources=[source])))
    cfg = dict(key='fixture', window=[2016, 2026], departments=[dict(
        code='CS', title_match='professor', listings=[dict(slot='Faculty', kind='main', url=url)])])
    monkeypatch.setattr(Q.P, 'data', lambda name, key=None: db if name == 'school-captures.sqlite' else tmp_path / name)
    monkeypatch.setattr(Q.P, 'reviewed_path', lambda name, key, **kw: manifest if name == 'dated-evidence.json' else tmp_path / name)
    monkeypatch.setattr(Q.S, 'get', lambda key: cfg)
    return raw, db, source, manifest, cfg


def rows(legacy):
    return R.dated_evidence('fixture', legacy[-1], {}, {'CS': re.compile('professor', re.I)})[0]


def test_reviewed_codec_recovers_names_without_rewriting_receipt(legacy):
    raw, db, _, _, _ = legacy
    result = rows(legacy)
    assert {r['name_listed'] for r in result} == {'Juan González', 'Amélie Marian'}
    assert {r['year'] for r in result} == {2019, 2020}
    assert all(r['source_encoding'] == 'windows-1252' for r in result)
    assert Q.inspect_sources('fixture', result)['findings'] == []
    with sqlite3.connect(db) as c:
        stored = c.execute('select raw_zlib,sha256,content_type from live').fetchone()
    assert zlib.decompress(stored[0]) == raw
    assert stored[1] == hashlib.sha256(raw).hexdigest()
    assert stored[2] == 'text/html'


def test_undeclared_codec_is_not_guessed(legacy):
    _, _, source, manifest, _ = legacy
    source.pop('source_encoding')
    manifest.write_text(json.dumps(dict(sources=[source])))
    with pytest.raises(ValueError, match='not verbatim'):
        rows(legacy)


@pytest.mark.parametrize('content_type,raw,encoding', [
    ('text/html; charset=utf-8', b'<p>Gonz\xe1lez</p>', 'windows-1252'),
    ('text/html; charset=windows-1252', b'<p>Gonz\xe1lez</p>', 'windows-1252'),
    ('text/html', b'<meta charset="windows-1252"><p>Gonz\xe1lez</p>', 'windows-1252'),
    ('text/html', '<p>González</p>'.encode(), 'windows-1252'),
    ('text/html', b'<p>Ada Able</p>', 'windows-1252'),
    ('application/pdf', b'%PDF-\xe1', 'windows-1252'),
    ('text/html', b'<p>Gonz\xe1lez</p>', 'utf-7'),
    ('text/html', b'<p>Gonz\x81lez</p>', 'windows-1252'),
    ('text/html', b'\xff\xfe<p>Gonz\xe1lez</p>', 'windows-1252'),
])
def test_reader_choice_cannot_override_known_or_unreadable_encoding(content_type, raw, encoding):
    with pytest.raises(ValueError):
        PE.reviewed_html_content_type(raw, content_type, encoding)


def test_declared_original_encoding_needs_no_reviewed_override(legacy):
    _, db, source, manifest, _ = legacy
    source.pop('source_encoding')
    manifest.write_text(json.dumps(dict(sources=[source])))
    with sqlite3.connect(db) as c:
        c.execute("update live set content_type='text/html; charset=windows-1252'")
    result = rows(legacy)
    assert Q.inspect_sources('fixture', result)['findings'] == []


def test_row_flag_alone_does_not_authorize_a_codec(legacy):
    result = rows(legacy)
    legacy[3].write_text(json.dumps(dict(sources=[])))
    findings = Q.inspect_sources('fixture', result)['findings']
    assert findings and {f['issue'] for f in findings} >= {'row_source_encoding_not_verified'}


def test_codec_does_not_excuse_changed_year_or_assertion(legacy):
    row = dict(rows(legacy)[0], year=2016)
    issues = {f['issue'] for f in Q.inspect_sources('fixture', [row])['findings']}
    assert {'row_source_encoding_not_verified', 'row_year_differs_from_observation'} <= issues


def test_codec_does_not_excuse_changed_original_bytes(legacy):
    result = rows(legacy)
    with sqlite3.connect(legacy[1]) as c:
        c.execute('update live set raw_zlib=?', (zlib.compress(b'Fabricated replacement'),))
    report = Q.inspect_sources('fixture', result)
    assert report['verified_sources'] == 0
    assert 'capture_bytes_or_status_invalid' in {f['issue'] for f in report['findings']}


def test_malformed_encoding_field_is_a_finding(legacy):
    row = dict(rows(legacy)[0], source_encoding=['windows-1252'])
    assert Q.inspect_sources('fixture', [row])['findings'][0]['issue'] == 'row_source_encoding_not_verified'

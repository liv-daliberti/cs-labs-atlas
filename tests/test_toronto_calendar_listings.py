import hashlib
import json
import sqlite3
import zlib

import pymupdf
import pytest

import listing_rows as R
import toronto_calendar_listings as T


TEXT = ('Computer Science\nFaculty List\n(As of April, 2024)\n'
        'University Professor Emeritus\nA. Elder, PhD\n'
        'Professor and Chair\nB. Chair, PhD\nProfessors\nB. Chair, PhD\n'
        'Associate Professor, Teaching Stream\nEmeritus\nC. Teacher, MSc\n'
        'Cross Appointed\nD. Cross, PhD (University of Toronto\n283\nComputer Science\nScarborough)\n'
        'Adjunct and Status Only\nE-S. Guest\nIntroduction\nZ. Not Faculty, PhD\n')


def pdf(text=TEXT, edition='2024-25', bookmark=True):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((30, 30), edition + ' Academic Calendar')
        doc.new_page().insert_text((30, 30), text, fontsize=9)
        if bookmark:
            doc.set_toc([[1, 'Computer Science', 2]])
        return doc.tobytes()


def test_complete_faculty_roles_keep_initials_category_quotes_and_campus_continuations():
    parsed = T.parse_pdf(pdf(), 2024)
    entries = parsed['entries']
    assert len(entries) == 6 and entries[-1]['name_listed'] == 'E-S. Guest'
    assert entries[3]['title'] == 'Associate Professor, Teaching Stream Emeritus'
    assert entries[4]['printed_entry'][-1] == 'Scarborough)'
    assert entries[4]['quote'] == 'D. Cross, PhD (University of Toronto [...] Cross Appointed'
    assert all('Not Faculty' not in e['name_listed'] for e in entries)
    assert parsed['date_quote'] == 'As of April, 2024'


@pytest.mark.parametrize('text,edition,bookmark,match', [
    (TEXT.replace('Introduction', 'Unfinished'), '2024-25', True, 'boundaries'),
    (TEXT.replace('Adjunct and Status Only', 'Unreviewed group'), '2024-25', True, 'incomplete'),
    (TEXT.replace('As of April, 2024', 'As of April, 2023'), '2024-25', True, 'date differs'),
    (TEXT, '2023-24', True, 'edition year'),
    (TEXT, '2024-25', False, 'bookmark'),
])
def test_partial_wrong_year_or_wrong_department_book_is_rejected(text, edition, bookmark, match):
    with pytest.raises(ValueError, match=match):
        T.parse_pdf(pdf(text, edition, bookmark), 2024)


def test_reviewed_font_mapping_is_span_scoped_and_rejects_unreviewed_fonts_or_glyphs():
    encoded = ''.join(chr(ord(c) - 29) for c in 'E-S. Guest')
    assert T.cid_span(encoded, 'Arial') == 'E-S. Guest'
    # Glyph 10 is an apostrophe; a real line break is added outside a span.
    assert T.cid_span(chr(10), 'Arial') == "'"
    with pytest.raises(ValueError, match='unreviewed font'):
        T.cid_span(encoded, 'Another font')
    with pytest.raises(ValueError, match='unreviewed font'):
        T.cid_span(chr(500), 'Arial')


@pytest.fixture
def source(tmp_path, monkeypatch):
    raw = pdf()
    parsed = T.parse_pdf(raw, 2024)
    sha = hashlib.sha256(raw).hexdigest()
    record = dict(dept='CS', year=2024, url='https://artsci.calendar.utoronto.ca/calendar.pdf',
                  sha256=sha, fetched_at='2026-12-11T02:40:53', source_type='official_arts_science_calendar',
                  expected_entries=6, entries_sha256=hashlib.sha256(json.dumps(parsed['entries'], ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
                  **{k: v for k, v in parsed.items() if k != 'entries'})
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(dict(school='toronto', sources=[record])))
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table live(url,status,sha256,raw_zlib,content_type,fetched_at)')
        con.execute('insert into live values(?,?,?,?,?,?)', (record['url'],200,sha,zlib.compress(raw),'application/pdf',record['fetched_at']))
    monkeypatch.setattr(T.P, 'reviewed_path', lambda *a, **kw: manifest)
    monkeypatch.setattr(T.P, 'data', lambda *a, **kw: db)
    monkeypatch.setattr(T, '_CACHE', {})
    return manifest, db


def test_original_receipt_controls_coverage_and_fetch_date_does_not_backdate_rows(source):
    assert R.catalog_listing_coverage('toronto') == [('CS',2024,'official Arts and Science calendar 2024','ok')]
    rows = R.catalog_person_rows('toronto')
    assert len(rows) == 6
    assert all(r['year'] == 2024 and r['observed'] == '2024' and r['fetched_at'].startswith('2026-12-11')
               and r['identity_status'] == 'initial_as_printed_unmerged' for r in rows)


@pytest.mark.parametrize('change,match', [('bytes','original bytes'), ('status','metadata'), ('count','entry review'), ('date','date_quote')])
def test_changed_original_incomplete_review_and_misquoted_date_cannot_close_a_year(source, change, match):
    manifest, db = source
    data = json.loads(manifest.read_text())
    if change == 'bytes':
        with sqlite3.connect(db) as con:
            con.execute('update live set raw_zlib=?', (zlib.compress(b'%PDF-altered'),))
    elif change == 'status':
        with sqlite3.connect(db) as con:
            con.execute('update live set status=403')
    elif change == 'count':
        data['sources'][0]['expected_entries'] = 5
    else:
        data['sources'][0]['date_quote'] = 'As of January, 2024'
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=match):
        T.verified_sources()

import hashlib
import json
import sqlite3
import zlib

import pymupdf
import pytest

import listing_rows as R
import washu_bulletin_listings as W


DEPARTMENT = 'Mechanical Engineering & Materials Science'
URL = 'https://bulletin.wustl.edu/about/prior/Bulletin_2020-21_Grad_Engineering.pdf'


def faculty_pdf(lines, *, faculty=True):
    doc = pymupdf.open()
    p = doc.new_page()
    p.insert_text((40, 40), 'Bulletin 2020-21 (01/15/21)', fontsize=10)
    p.insert_text((40, 65), DEPARTMENT, fontsize=14, fontname='hebo')
    y = 90
    if faculty:
        p.insert_text((40, y), 'Faculty', fontsize=14, fontname='hebo')
        y += 20
    for text, size, bold in lines:
        p.insert_text((40, y), text, fontsize=size, fontname='hebo' if bold else 'helv')
        y += 18
    p.insert_text((40, y + 5), 'Degree Requirements', fontsize=14, fontname='hebo')
    doc.set_toc([[1, DEPARTMENT, 1]])
    raw = doc.tobytes()
    doc.close()
    return raw


def retained_source(tmp_path, raw, expected):
    db = tmp_path / 'source.sqlite'
    index = b'<a href="Bulletin_2020-21_Grad_Engineering.pdf">2020-21</a>'
    sha = hashlib.sha256(raw).hexdigest()
    with sqlite3.connect(db) as c:
        c.execute('create table live(url,status,sha256,raw_zlib,fetched_at)')
        for url, body in [('https://bulletin.wustl.edu/about/prior/', index), (URL, raw)]:
            c.execute('insert into live values(?,?,?,?,?)',
                      (url, 200, hashlib.sha256(body).hexdigest(), zlib.compress(body), '2026-12-10T12:00:00'))
    src = dict(url=URL, sha256=sha, academic_edition='2020-21', printed_date='2021-01-15',
               reviewed_department_counts=dict(MEMS=expected))
    manifest = tmp_path / 'review.json'
    manifest.write_text(json.dumps(dict(school='washu', sources=[src])))
    return manifest, db


def test_suffixes_and_printed_engineering_degrees_are_retained():
    lines = [('Adjunct Instructors', 12, True), ('John D. Biggs', 8, True), ('MEng, Washington University', 8, False),
             ('Robert Heider', 8, True), ('MME, Washington University', 8, False),
             ('Professors Emeriti', 12, True), ('Wallace B. Diboll Jr.', 8, True), ('MSME, University', 8, False)]
    audit = []
    parsed = W.parse_pdf(faculty_pdf(lines), audit=audit)['MEMS']
    assert not audit
    assert [e['name'] for e in parsed] == ['John D. Biggs', 'Robert Heider', 'Wallace B. Diboll Jr.']
    assert parsed[-1]['section'] == 'Professors Emeriti'


def test_three_bold_url_lines_keep_the_person_and_home_department():
    lines = [('Joint Faculty', 12, True),
             ('Richard L. Axelbaum (Energy, Environmental & Chemical', 8, True),
             ('Engineering) (https://engineering.wustl.edu/faculty/Richard-', 8, True),
             ('Axelbaum.html)', 8, True), ('Stifel Professor', 8, False), ('PhD, University', 8, False)]
    audit = []
    parsed = W.parse_pdf(faculty_pdf(lines), audit=audit)['MEMS']
    assert not audit and len(parsed) == 1
    assert parsed[0]['name'] == 'Richard L. Axelbaum'
    assert parsed[0]['profile'].endswith('/Richard-Axelbaum.html')
    assert W.heading_rank(parsed[0]['section'])[0] == 'courtesy'


def test_verified_edition_preserves_print_and_fetch_dates_separately(tmp_path):
    raw = faculty_pdf([('Professors', 12, True), ('Ada Able', 8, True), ('PhD, University', 8, False)])
    manifest, db = retained_source(tmp_path, raw, 1)
    source, = W.verified_sources('washu', manifest, db)
    assert source['year'] == 2020 and source['printed_date'] == '2021-01-15'
    assert source['fetched_at'] == '2026-12-10T12:00:00'
    assert source['entries'][0]['section'] == 'Professors'


@pytest.mark.parametrize('problem', ['hash', 'count', 'printed_date', 'edition', 'index', 'duplicate_source', 'missing_name'])
def test_incomplete_or_misbound_sources_cannot_close_a_roster_year(tmp_path, problem):
    lines = [('Professors', 12, True), ('Ada Able', 8, True), ('PhD, University', 8, False)]
    if problem == 'missing_name':
        lines += [('Bob Baker', 8, True), ('Unrecognized credential', 8, False)]
    manifest, db = retained_source(tmp_path, faculty_pdf(lines), 1)
    data = json.loads(manifest.read_text())
    if problem == 'hash':
        with sqlite3.connect(db) as c:
            c.execute('update live set raw_zlib=? where url=?', (zlib.compress(b'changed'), URL))
    elif problem == 'count':
        data['sources'][0]['reviewed_department_counts']['MEMS'] = 2
    elif problem == 'printed_date':
        data['sources'][0]['printed_date'] = '2020-01-15'
    elif problem == 'edition':
        data['sources'][0]['academic_edition'] = '2019-20'
    elif problem == 'index':
        with sqlite3.connect(db) as c:
            c.execute("delete from live where url='https://bulletin.wustl.edu/about/prior/'")
    elif problem == 'duplicate_source':
        data['sources'] *= 2
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        W.verified_sources('washu', manifest, db)


def test_historical_row_quote_includes_its_actual_shared_role_heading(monkeypatch):
    record = dict(quote='Faculty Chair Ada Able PhD, University Professors Bob Baker PhD, University',
                  academic_edition='2016-17', printed_date='2016-10-04', source_url=URL, sha256='source')
    monkeypatch.setattr(R, '_washu_bulletin_sections', lambda key: [('CSE', 2016, 'Bulletin', 'ok', record)])
    monkeypatch.setattr(R, '_washu_reviewed_sources', lambda key: [])
    rows = R.washu_bulletin_person_rows('washu')
    assert rows and all(t in r['quote'] for r in rows for t in r['titles'])

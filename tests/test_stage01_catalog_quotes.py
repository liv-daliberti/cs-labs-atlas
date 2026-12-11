import ucla_catalog_listings as U
import listing_rows as R


def test_catalog_rows_quote_the_actual_plural_heading_and_printed_pdf_name(monkeypatch):
    text = ["Professors Emeriti", "LievenVandenberghe, PhD"]
    _, entries, unread = U.roster(text)
    assert not unread
    rec = dict(pdf_created='2020-05-01', target_url='catalog.pdf', sha256='sha')
    monkeypatch.setattr(U, 'verified_sections', lambda key: [('CS', 2020, 'catalog', 'ok', rec, entries)])
    called = []
    def rank(titles):
        called.append(titles)
        return 'emeritus'
    row, = U.person_rows('ucla', rank)
    assert row['name_listed'] == 'Lieven Vandenberghe'
    assert row['quote_name'] == 'LievenVandenberghe'
    assert row['titles'] == ['Professors Emeriti']
    assert row['quote'] == 'Professors Emeriti [...] LievenVandenberghe, PhD'
    assert row['quote_name'] in row['quote']
    assert called == [['Professor Emeritus']]
    assert row['observed'] == '2020-05-01'


def test_vt_catalog_initials_have_a_separate_verified_full_name_basis(tmp_path, monkeypatch):
    import hashlib
    import json
    import sqlite3
    import zlib
    raw = b'<p>BALCI, Osman, Prof. of Computer Science.</p>'
    sha = hashlib.sha256(raw).hexdigest()
    person = dict(name='Osman Balci', quote='BALCI, Osman, Prof. of Computer Science.',
                  url='directory', raw_sha256=sha)
    catalog_line = 'Professors: O. Balci'
    record = dict(admitted_to_draft_census=True, status='exact_year_unique', year=2016,
                  printed='O. Balci', role='Professors', catalog_source_url='catalog',
                  catalog_source_sha256='catalog-sha', catalog_line=catalog_line,
                  same_year_full_name_entries=[person])
    doc = dict(school='vt', original_capture_store='directory.sqlite', records=[record],
               by_status=dict(exact_year_unique=1))
    (tmp_path / 'faculty-directory-identity-matches.json').write_text(json.dumps(doc))
    (tmp_path / 'catalog-listing-sources.json').write_text(json.dumps(dict(records=[dict(
        start_year=2016, source_url='catalog', raw_sha256='catalog-sha', role_lines=[catalog_line])])) )
    with sqlite3.connect(tmp_path / 'directory.sqlite') as con:
        con.execute('create table captures(year,url,sha256,body_zlib)')
        con.execute('insert into captures values(?,?,?,?)', (2016, 'directory', sha, zlib.compress(raw)))
    monkeypatch.setattr(R.P, 'ROOT', tmp_path)
    monkeypatch.setattr(R.P, 'data', lambda name, key: tmp_path / name)
    row, = R.vt_paired_directory_rows('vt')
    assert row['name_listed'] == 'Osman Balci'
    assert row['quote_name'] == 'O. Balci'
    assert row['quote_name'] in row['quote']
    assert row['identity_basis']['quote'] == person['quote']

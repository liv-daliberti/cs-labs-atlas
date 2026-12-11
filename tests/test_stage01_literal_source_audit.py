"""A quotation cannot prove itself merely by containing the claimed words."""
import hashlib
import sqlite3
import zlib

import pytest

import stage01_quality as Q


@pytest.fixture
def source(tmp_path, monkeypatch):
    raw = '<h2>Associate Professor</h2><p>曹 家浩</p><p>Research interests: computing</p>'.encode()
    sha = hashlib.sha256(raw).hexdigest()
    db = tmp_path / 'sources.sqlite'
    with sqlite3.connect(db) as c:
        c.execute('create table live(url,status,sha256,raw_zlib,content_type,text)')
        c.execute('insert into live values(?,?,?,?,?,?)',
                  ('https://u.edu/faculty', 200, sha, zlib.compress(raw), 'text/html; charset=gbk', 'Invented cached text'))
    monkeypatch.setattr(Q.P, 'data', lambda name, key: db if name == 'school-captures.sqlite' else tmp_path / name)
    return db, dict(capture_url='https://u.edu/faculty', sha256=sha, name_listed='曹家浩', quote_name='曹 家浩',
                    titles=['Associate Professor'], quote='曹 家浩 [...] Associate Professor')


def test_preceding_heading_and_printed_name_are_literal_in_original(source):
    _, row = source
    assert Q.inspect_sources('fixture', [row])['findings'] == []


def test_name_and_title_inside_a_fabricated_quote_do_not_prove_it(source):
    _, row = source
    row['quote'] = '曹 家浩 Associate Professor appointed in 2018'
    findings = Q.inspect_sources('fixture', [row])['findings']
    assert [f['issue'] for f in findings] == ['row_quote_not_literal_in_original']


def test_cached_text_cannot_supply_a_missing_excerpt(source):
    db, row = source
    row['quote'] = '曹 家浩 [...] Associate Professor [...] Invented cached text'
    with sqlite3.connect(db) as c:
        c.execute('update live set text=?', (row['quote'],))
    assert Q.inspect_sources('fixture', [row])['findings'][0]['issue'] == 'row_quote_not_literal_in_original'


def test_unprinted_join_requires_explicit_omission(source):
    _, row = source
    row['quote'] = '曹 家浩 Associate Professor'
    assert Q.inspect_sources('fixture', [row])['findings'][0]['issue'] == 'row_quote_not_literal_in_original'


def test_every_omission_fragment_must_be_present(source):
    _, row = source
    row['quote'] += ' [...] Tenured since 2018'
    assert Q.inspect_sources('fixture', [row])['findings'][0]['issue'] == 'row_quote_not_literal_in_original'


def test_corrupt_body_never_supplies_literal_support(source):
    db, row = source
    with sqlite3.connect(db) as c:
        c.execute('update live set raw_zlib=?', (zlib.compress(row['quote'].encode()),))
    result = Q.inspect_sources('fixture', [row])
    assert result['verified_sources'] == 0
    assert [f['issue'] for f in result['findings']] == ['capture_bytes_or_status_invalid']


def test_public_contact_redaction_does_not_change_literal_assertion():
    original = b'<p>Ada Able Professor contact@example.edu</p>'
    quote = 'Ada Able Professor [email removed]'
    assert Q.literal_source_quotes(original, 'text/html', 'https://u.edu', {quote}) == {quote}


def test_source_embedded_roster_quote_can_remain_literal_raw_source():
    original = b'<script>var roster=[{name: "Ada Able", title: "Professor"}];</script>'
    quote = '{name: "Ada Able", title: "Professor"}'
    assert Q.literal_source_quotes(original, 'text/html', 'https://u.edu', {quote}) == {quote}


def test_pdf_excerpts_are_rebuilt_from_the_actual_document():
    import pymupdf
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 50), 'Faculty List\nProfessor\nAda Able')
        original = doc.tobytes()
    quote = 'Ada Able [...] Professor'
    fake = 'Ada Able [...] Professor [...] Started in 2018'
    assert Q.literal_source_quotes(original, 'application/pdf', 'https://u.edu/book.pdf', {quote, fake}) == {quote}

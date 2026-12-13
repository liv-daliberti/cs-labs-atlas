"""A newer challenge cannot hide a hash-verified census source already saved."""
import hashlib
import sqlite3
import zlib
from types import SimpleNamespace

import labpage_audit as L
import pytest


@pytest.mark.parametrize('table', ['live', 'captures', 'js_render'])
def test_retained_listing_requires_exact_original_body_and_source(tmp_path, monkeypatch, table):
    url = 'https://example.edu/faculty'
    if table == 'captures':
        url = 'https://web.archive.org/web/20160310013431id_/http://example.edu/faculty'
    body = b'<h2>Ada Example</h2><a href="https://ada.example">Personal Webpage</a>'
    sha = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'saved.sqlite'
    digest, raw = ('dom_sha256', 'dom_zlib') if table == 'js_render' else ('sha256', 'raw_zlib')
    address, status = ('capture_url', 'http_status') if table == 'captures' else ('url', 'status')
    with sqlite3.connect(db) as con:
        con.execute(f'CREATE TABLE {table}({address}, {status}, {digest}, {raw}, fetched_at)')
        con.execute(f'INSERT INTO {table} VALUES(?,?,?,?,?)', (url, 200, sha, zlib.compress(body), '2026-12-11'))
    monkeypatch.setattr(L.P, 'data', lambda *args: db)
    row = L.retained_listing_source('school', dict(url=url, sha256=sha))
    assert row['content'] == body and row['sha256'] == sha
    assert row['fetched_at'] == '2026-12-11'
    assert row['retained_source'].endswith(':' + table)
    if table == 'captures':
        assert L.link_base(row, url) == 'http://example.edu/faculty'
    assert L.retained_listing_source('school', dict(url=url + '/other', sha256=sha)) is None
    with sqlite3.connect(db) as con:
        con.execute(f'UPDATE {table} SET {raw}=?', (zlib.compress(b'changed body'),))
    assert L.retained_listing_source('school', dict(url=url, sha256=sha)) is None


def test_retained_listing_does_not_trust_failed_capture_or_missing_hash(tmp_path, monkeypatch):
    db = tmp_path / 'saved.sqlite'
    body = b'refused'
    sha = hashlib.sha256(body).hexdigest()
    with sqlite3.connect(db) as con:
        con.execute('CREATE TABLE live(url, status, sha256, raw_zlib)')
        con.execute('INSERT INTO live VALUES(?,?,?,?)', ('https://example.edu', 403, sha, zlib.compress(body)))
    monkeypatch.setattr(L.P, 'data', lambda *args: db)
    assert L.retained_listing_source('school', dict(url='https://example.edu', sha256=sha)) is None
    assert L.retained_listing_source('school', dict(url='https://example.edu')) is None


def test_alumni_profile_url_does_not_assign_a_students_homepage_to_the_adviser():
    body = (b'<section><h2>Jong-Hyeok Lee</h2><a href="https://kle.example/professor">Homepage</a></section>'
            b'<section><h2>WonKee Lee</h2><a href="https://sites.google.com/view/wklee">Homepage</a></section>')
    kit = SimpleNamespace(names=SimpleNamespace(match_one=lambda a, b: a == b))
    got = L.profile_outgoing_links(kit, dict(content=body), 'https://nlp.example/people/alumni-jong-hyeok-lee', ['Jong-Hyeok Lee'])
    assert got == [('https://kle.example/professor', 'Homepage')]


def test_feedback_and_identity_indices_are_rejected_before_any_fetch():
    domain = r'smu\.edu\.sg'
    assert not L.website_candidate('https://www.smu.edu.sg/form/website-feedback?url_page=profile', domain)
    for host in ['dblp.org', 'dblp.dagstuhl.de', 'dblp.uni-trier.de']:
        assert not L.website_candidate(f'https://{host}/pid/l/Someone.html', domain)
    assert not L.website_candidate('https://example.edu/cv.pdf', domain)
    assert L.website_candidate('https://sites.google.com/view/adas-lab', domain)
    assert L.website_candidate('https://computing.smu.edu.sg/~ada/', domain)

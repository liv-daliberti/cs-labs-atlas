"""lab_websites.js_render_views: a Selenium-rendered page (tools/js_render_capture.py, table js_render) is evidence for website verification only
when its stored DOM bytes hash to the recorded dom_sha256 (ASU 2026-12-17: gsl.lab.asu.edu/people/ names 'Yalin Wang, Director' only after rendering)."""
import hashlib
import sqlite3
import zlib

import atlas_paths as P
import lab_websites as L


def store(tmp_path, rows):
    db = tmp_path / 'school-captures.sqlite'
    con = sqlite3.connect(db)
    con.execute('create table js_render (url text, fetched_at text, status text, dom_sha256 text, dom_zlib blob)')
    con.executemany('insert into js_render values (?,?,?,?,?)', rows)
    con.commit()
    con.close()
    return db


def test_rendered_dom_is_read_when_its_hash_matches(tmp_path, monkeypatch):
    dom = b'<html><body>Yalin Wang, Director</body></html>'
    sha = hashlib.sha256(dom).hexdigest()
    db = store(tmp_path, [('https://gsl.lab.asu.edu/people/', 't', 'ok', sha, zlib.compress(dom))])
    monkeypatch.setattr(P, 'data', lambda name, school=None, **kw: db)
    assert L.js_render_views('asu', {sha}) == [('https://gsl.lab.asu.edu/people/', sha, dom)]


def test_mismatched_or_failed_render_is_not_evidence(tmp_path, monkeypatch):
    dom = b'<html><body>Yalin Wang</body></html>'
    sha = hashlib.sha256(dom).hexdigest()
    db = store(tmp_path, [('https://a/', 't', 'ok', sha, zlib.compress(b'other bytes')),
                          ('https://b/', 't', 'challenge', sha, zlib.compress(dom))])
    monkeypatch.setattr(P, 'data', lambda name, school=None, **kw: db)
    assert L.js_render_views('asu', {sha}) == []
    assert L.js_render_views('asu', set()) == []

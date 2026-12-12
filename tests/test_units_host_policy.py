import json
import sqlite3
import zlib

import cs_related_school as C


def store():
    con = sqlite3.connect(':memory:')
    con.execute('create table captures (capture_url, page_url, department, wayback_timestamp, http_status, sha256, text)')
    con.execute('create table live (url, fetched_at, status, sha256, raw_zlib)')
    con.execute('create table js_render (url, fetched_at, status, dom_sha256, dom_zlib)')
    return con


def config(monkeypatch, con):
    monkeypatch.setattr(C.W, 'con', lambda key: con)
    monkeypatch.setattr(C.S, 'get', lambda key: {
        'affiliated_units': [dict(code='X', listings=['blocked.example/faculty', 'archive.example/faculty'])],
        'hosts': [dict(host='blocked.example', use='none'), dict(host='archive.example', use='wayback-only')],
    })


def test_collection_does_not_consult_barred_host_or_archived_redirect(monkeypatch, tmp_path):
    con = store()
    config(monkeypatch, con)
    calls = []

    def cdx(con, url, **kwargs):
        calls.append(url)
        return [dict(timestamp='20260101000000', original='https://blocked.example/faculty')]

    monkeypatch.setattr(C.W, 'cdx_rows', cdx)
    monkeypatch.setattr(C.W, 'live', lambda *a, **k: (_ for _ in ()).throw(AssertionError('live fetch forbidden')))
    monkeypatch.setattr(C.W, 'capture', lambda *a, **k: (_ for _ in ()).throw(AssertionError('barred archive target')))
    output = tmp_path / 'units.json'
    monkeypatch.setattr(C.P, 'data_w', lambda *a: output)
    C.units('test')
    assert calls == ['archive.example/faculty']
    assert json.loads(output.read_text())['units']['X']['captures'] == 0


def test_stored_pages_obey_current_source_host_policy(monkeypatch):
    con = store()
    config(monkeypatch, con)
    for host in ['blocked.example', 'archive.example']:
        url = 'https://' + host + '/faculty'
        cap = 'https://web.archive.org/web/20260101000000id_/' + url
        con.execute('insert into captures values (?,?,?,?,?,?,?)',
                    (cap, url, 'X', '20260101000000', 200, host, 'Professor Archive Person'))
        con.execute('insert into live values (?,?,?,?,?)',
                    (url, '2026-01-01', 200, 'live', zlib.compress(b'<p>Professor Live Person</p>')))
        con.execute('insert into js_render values (?,?,?,?,?)',
                    (url, '2026-01-02', 'ok', 'render', zlib.compress(b'<p>Professor Render Person</p>')))
    # A shared department code must not admit the barred source's capture.
    pages = C.unit_pages('test')
    assert len(pages) == 1
    assert pages[0][2] == 'archive.example'
    assert pages[0][4] == 'Professor Archive Person'


def test_archived_pagination_checks_links_and_original_capture_targets(monkeypatch):
    import listing_formats as LF
    con = store()
    config(monkeypatch, con)
    monkeypatch.setattr(C.W, 'raw_html', lambda *args: 'directory')
    monkeypatch.setattr(LF, 'is_paged', lambda html: True)
    monkeypatch.setattr(LF, 'page_links', lambda *args: {
        1: 'https://blocked.example/faculty?page=1',
        2: 'https://archive.example/faculty?page=2',
    })
    calls = []

    def cdx(con, want):
        calls.append(want)
        return [dict(timestamp='20260101000000', original='https://blocked.example/faculty?page=2'),
                dict(timestamp='20260102000000', original='https://archive.example/faculty?page=2')]

    monkeypatch.setattr(C, 'page_cdx_all_years', cdx)
    captures = []
    monkeypatch.setattr(C.W, 'capture', lambda con, ts, original, *args: captures.append(original))
    n = C.unit_pages_of(con, 'cap', dict(timestamp='20260101000000', original='https://archive.example/faculty'),
                        'X', 'archive.example/faculty', key='test')
    assert n == 1
    assert calls == ['archive.example/faculty?page=2']
    assert captures == ['https://archive.example/faculty?page=2']

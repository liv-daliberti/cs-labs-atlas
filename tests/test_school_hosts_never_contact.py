"""school_hosts: a use = none charter host on the never-contact list (dblp.org, orcid.org, the Wayback Machine) is recorded without any request."""
import json
import sqlite3
import school_hosts as H


def test_dblp_use_none_is_not_contacted(monkeypatch, tmp_path):
    calls = []
    cfg = {'hosts': [{'host': 'dblp.org', 'use': 'none', 'purpose': 'local dump only'},
                     {'host': 'example.edu', 'use': 'none', 'purpose': 'x'}]}
    monkeypatch.setattr(H.S, 'get', lambda key: cfg)
    monkeypatch.setattr(H.W, 'con', lambda key: type('C', (), {'execute': lambda self, *a, **k: type('R', (), {'fetchone': lambda s: None})()})())
    monkeypatch.setattr(H.W, 'robots_row', lambda c, host, refresh=False: (calls.append(host) or (200, 'User-agent: *\nDisallow:\n')))
    out = tmp_path / 'hosts.json'
    monkeypatch.setattr(H.P, 'data_w', lambda name, key: out)
    assert H.main('x') is True
    assert calls == ['example.edu']
    rows = json.loads(out.read_text())['hosts']
    assert rows[0]['robots'] == 'not_fetched' and rows[0]['consistent'] is True


def test_live_host_without_probe_is_not_consistent(monkeypatch, tmp_path):
    con = sqlite3.connect(':memory:')
    con.execute('create table blocked(host,why)')
    monkeypatch.setattr(H.S, 'get', lambda key: {'hosts': [dict(host='u.edu', use='live', probe='')]})
    monkeypatch.setattr(H.W, 'con', lambda key: con)
    monkeypatch.setattr(H.W, 'robots_row', lambda *a, **kw: (200, 'User-agent: *\nAllow: /'))
    monkeypatch.setattr(H.W, 'live', lambda *a, **kw: (_ for _ in ()).throw(AssertionError('no probe URL, no request')))
    monkeypatch.setattr(H.P, 'data_w', lambda *a: tmp_path / 'hosts.json')
    assert H.main('u') is False
    row = json.loads((tmp_path / 'hosts.json').read_text())['hosts'][0]
    assert 'use = live but no probe URL' in row['problems']
    con.close()


def test_unfetched_live_probe_cannot_pass_with_allowed_robots(monkeypatch, tmp_path):
    con = sqlite3.connect(':memory:')
    con.execute('create table blocked(host,why)')
    monkeypatch.setattr(H.S, 'get', lambda key: {'hosts': [dict(host='u.edu', use='live', probe='https://u.edu/')]})
    monkeypatch.setattr(H.W, 'con', lambda key: con)
    monkeypatch.setattr(H.W, 'robots_row', lambda *a, **kw: (200, 'User-agent: *\nAllow: /'))
    monkeypatch.setattr(H.W, 'live', lambda *a, **kw: None)
    monkeypatch.setattr(H.P, 'data_w', lambda *a: tmp_path / 'hosts.json')
    assert H.main('u') is False
    assert 'live probe was not fetched' in json.loads((tmp_path / 'hosts.json').read_text())['hosts'][0]['problems']
    con.close()

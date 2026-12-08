"""Owner 2026-12-08 (D-0130): the relaxed robots.txt rule for paper URLs is standard, in the campaign rounds and the school loops."""
import json
import re
import sqlite3
from types import SimpleNamespace

import robots_papers as RP

WRAPPER = SimpleNamespace(LOGIN_HOST=re.compile(r'^login\.'), PUBLISHER=re.compile(r'(?:^|\.)elsevier\.com$'))


def test_on_unless_switched_off(monkeypatch):
    monkeypatch.delenv(RP.ENV, raising=False)
    assert RP.enabled()
    monkeypatch.setenv(RP.ENV, '1')
    assert RP.enabled()
    monkeypatch.setenv(RP.ENV, '0')
    assert not RP.enabled()


def store(tmp_path):
    db = sqlite3.connect(tmp_path / 'catalog.sqlite')
    db.executescript("""create table works(id text, status text);
        create table attempts(id integer primary key, work_id text, url text, observed_at text, status text, detail text);
        insert into works values('w1','unavailable'),('w2','downloaded'),('w3','unavailable'),('w4','unavailable');
        insert into attempts values(1,'w1','https://repo.example.edu/a.pdf','t','unavailable','robots.txt disallows URL');
        insert into attempts values(2,'w2','https://repo.example.edu/b.pdf','t','unavailable','robots.txt disallows URL');
        insert into attempts values(3,'w3','https://www.elsevier.com/c.pdf','t','unavailable','robots.txt disallows URL');
        insert into attempts values(4,'w4','https://repo.example.edu/d.pdf','t','unavailable','HTTP 404');""")
    db.commit()
    db.close()


def left(tmp_path):
    with sqlite3.connect(tmp_path / 'catalog.sqlite') as db:
        return sorted(r[0] for r in db.execute('select id from attempts'))


def test_reopen_asks_robots_refusals_again_once_on_open_hosts(tmp_path, monkeypatch):
    monkeypatch.delenv(RP.ENV, raising=False)
    store(tmp_path)
    assert RP.reopen(tmp_path, WRAPPER) == 1
    # only the refusal of a work without a copy, on a host the rule opens; publishers and other failures stay
    assert left(tmp_path) == [2, 3, 4]
    logged = [json.loads(line) for line in (tmp_path / 'staged' / 'requeued-attempts.jsonl').read_text().splitlines()]
    assert [r['id'] for r in logged] == [1]
    assert json.loads((tmp_path / RP.MARKER).read_text())['reopened'] == 1
    # a later refusal under the relaxed rule is final: the store is reopened only once
    with sqlite3.connect(tmp_path / 'catalog.sqlite') as db:
        db.execute("insert into attempts values(5,'w1','https://repo.example.edu/a.pdf','t','unavailable','robots.txt disallows URL')")
    assert RP.reopen(tmp_path, WRAPPER) is None
    assert left(tmp_path) == [2, 3, 4, 5]


def test_reopen_does_nothing_when_switched_off(tmp_path, monkeypatch):
    monkeypatch.setenv(RP.ENV, '0')
    store(tmp_path)
    assert RP.reopen(tmp_path, WRAPPER) is None
    assert left(tmp_path) == [1, 2, 3, 4]
    assert not (tmp_path / RP.MARKER).exists()

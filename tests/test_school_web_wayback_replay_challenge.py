"""Owner 2026-11-25: a Wayback replay whose archived body is the original site's bot check counts against that snapshot
only; web.archive.org stays open. A refusal or challenge the archive itself serves (non-200) still blocks it."""
import zlib

import pytest
import requests

import school_web as W

CHALLENGE = b'<html><body><script src="https://challenges.cloudflare.com/x.js"></script>cf_chl_opt</body></html>'
SNAP = 'https://web.archive.org/web/20191231081245id_/http://parked.example/'
NEXT = 'https://web.archive.org/web/20200101000000id_/http://other.example/'


class R:
    def __init__(self, status, body):
        self.status_code, self.content, self.headers = status, body, {'Content-Type': 'text/html'}


@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setattr(W, 'db_path', lambda key: tmp_path / 'captures.sqlite')
    monkeypatch.setattr(W, '_blocked', set())
    monkeypatch.setattr(W, 'robots_ok', lambda c, url, **kw: (True, 0))
    monkeypatch.setattr(W.time, 'sleep', lambda s: None)
    c = W.con('test')
    yield c
    c.close()


def test_archived_challenge_closes_the_snapshot_not_the_archive(con, monkeypatch):
    monkeypatch.setattr(requests, 'get', lambda *a, **k: R(200, CHALLENGE))
    st, _, _ = W.live(con, SNAP)
    assert st == 999
    assert 'web.archive.org' not in W._blocked
    assert con.execute('select count(*) from blocked').fetchone()[0] == 0
    W._blocked.clear()
    c2 = W.con('test')   # a new process re-reads the store: the 999 receipt is per snapshot
    assert 'web.archive.org' not in W._blocked
    monkeypatch.setattr(requests, 'get', lambda *a, **k: R(200, b'<html>people</html>'))
    assert W.live(c2, NEXT)[0] == 200
    assert W.live(c2, SNAP)[0] == 999   # the snapshot itself is never retried
    c2.close()


def test_stored_old_block_row_for_an_archived_challenge_is_rejudged(con):
    con.execute('insert into live values (?,?,?,?,?,?,?)', (SNAP, 'now', 999, None, 'text/html', zlib.compress(CHALLENGE), None))
    con.execute('create table if not exists live_transport (url text primary key, http_status int, classified_status int, sha256 text)')
    con.execute('insert into live_transport values (?,?,?,?)', (SNAP, 200, 999, None))
    con.execute('insert into blocked values (?,?,?)', ('web.archive.org', 'now', f'challenge at {SNAP}'))
    con.commit()
    W._blocked.clear()
    c2 = W.con('test')
    assert 'web.archive.org' not in W._blocked
    c2.close()


@pytest.mark.parametrize('status', [403, 429, 503])
def test_archive_served_refusal_or_challenge_still_blocks(con, monkeypatch, status):
    monkeypatch.setattr(requests, 'get', lambda *a, **k: R(status, CHALLENGE))
    W.live(con, SNAP)
    assert 'web.archive.org' in W._blocked


def test_live_site_challenge_still_blocks_its_host(con, monkeypatch):
    monkeypatch.setattr(requests, 'get', lambda *a, **k: R(200, CHALLENGE))
    W.live(con, 'https://parked.example/')
    assert 'parked.example' in W._blocked

"""D-0106 (2026-12-02): opt-in ATLAS_ROBOTS_D0106=1 lifts an unreadable / generic robots refusal for one page; AI-named Disallows stay honoured.
OFF (the default) is the old behaviour."""
import sqlite3
import zlib
from types import SimpleNamespace

import pytest

import labpage_audit as A
import robots_d0106 as D
import school_web as W

GENERIC = 'User-agent: *\nDisallow: /\n'
GPT = 'User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n'
CLAUDE = 'User-agent: ClaudeBot\nDisallow: /people/\n'
URL = 'https://cs.example.edu/people/alice'


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(D.ENV, '1')


@pytest.fixture
def off(monkeypatch):
    monkeypatch.delenv(D.ENV, raising=False)


def _row(monkeypatch, status, body):
    monkeypatch.setattr(W, 'robots_row', lambda *a, **k: (status, body))
    monkeypatch.setattr(W, 'robots_ruled_no_rules', lambda *a, **k: False)
    monkeypatch.setattr(W, '_d0106_urls', {})


# ---- school_web.robots_ok
def test_off_is_the_old_behaviour(off, monkeypatch):
    for st, body in [(200, GENERIC), (503, ''), (200, CLAUDE)]:
        _row(monkeypatch, st, body)
        assert W.robots_ok(None, URL)[0] is False
        assert W._d0106_urls == {}


def test_off_ignores_gptbot_as_before(off, monkeypatch):
    _row(monkeypatch, 200, GPT)
    assert W.robots_ok(None, URL)[0] is True   # GPTBot is not in AI_AGENTS: the old behaviour, unchanged


def test_on_generic_disallow_is_allowed_and_noted(on, monkeypatch):
    _row(monkeypatch, 200, GENERIC)
    ok, delay = W.robots_ok(None, URL)
    assert ok and delay == 2.0 and W._d0106_urls == {URL: 200}


@pytest.mark.parametrize('status,body', [(503, ''), (500, 'x'), (403, ''), (429, ''), (-1, ''), (301, ''), (200, '<html><title>Access denied</title></html>')])
def test_on_unreadable_robots_is_allowed(on, monkeypatch, status, body):
    _row(monkeypatch, status, body)
    assert W.robots_ok(None, URL)[0] is True


@pytest.mark.parametrize('body', [CLAUDE, 'User-agent: anthropic-ai\nDisallow: /\n', 'User-agent: Claude-User\nDisallow: /people\n',
                                  'User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n',
                                  'User-agent: HomogenizingScienceResearch\nDisallow: /\n'])
def test_on_our_crawler_named_disallow_still_blocks(on, monkeypatch, body):
    _row(monkeypatch, 200, body)
    assert W.robots_ok(None, URL)[0] is False
    assert W._d0106_urls == {}


def test_on_ai_group_allow_wins_and_crawl_delay_still_binds(on, monkeypatch):
    _row(monkeypatch, 200, 'User-agent: ClaudeBot\nAllow: /people/\nDisallow: /\nCrawl-delay: 12\n\nUser-agent: *\nDisallow: /\n')
    assert W.robots_ok(None, URL) == (True, 12.0)


def test_live_stores_the_d0106_note(on, monkeypatch, tmp_path):
    monkeypatch.setattr(W, '_blocked', set())
    monkeypatch.setattr(W, 'db_path', lambda key: tmp_path / 'c.sqlite')
    _row(monkeypatch, 200, GENERIC)
    monkeypatch.setattr(W, '_last', {})
    monkeypatch.setattr(W.time, 'sleep', lambda s: None)
    import requests
    monkeypatch.setattr(requests, 'get', lambda *a, **k: SimpleNamespace(content=b'<html>hi</html>', status_code=200, headers={'Content-Type': 'text/html'}))
    c = W.con('fx')
    assert W.live(c, URL)[0] == 200
    assert c.execute('select robots_status, note from live_robots_note where url=?', (URL,)).fetchone() == (200, 'd0106')


# ---- the shared helper
def test_decide_core():
    assert D.decide(200, GENERIC, URL) and D.decide(404, '', URL) and D.decide(None, b'', URL)
    assert D.decide(200, GPT, URL) and not D.decide(200, CLAUDE, URL)   # D-0141: only our crawler's name binds
    assert D.decide(200, CLAUDE, 'https://cs.example.edu/about')   # path outside the AI group's Disallow


def test_enabled_reads_the_environment(monkeypatch):
    monkeypatch.delenv(D.ENV, raising=False)
    assert not D.enabled()
    monkeypatch.setenv(D.ENV, '0')
    assert not D.enabled()
    monkeypatch.setenv(D.ENV, '1')
    assert D.enabled()


# ---- labpage_audit.Kit._robots_gate
_n = [0]


def _kit(tmp_path, st, body):
    _n[0] += 1
    db = tmp_path / f's{_n[0]}.sqlite'
    c = sqlite3.connect(db)
    c.execute('create table captures (id integer primary key autoincrement, url text, final_url text, capture_url text, fetched_at text, status int, sha256 text, '
              'content_type text, content blob, error text, copied_from text)')
    c.execute('insert into captures (url,capture_url,status,content,error,fetched_at) values (?,?,?,?,?,?)',
              ('https://cs.example.edu/robots.txt', None, st, zlib.compress(body.encode()), None, '2026-12-02T00:00:00'))
    c.commit()
    c.close()
    k = A.Kit.__new__(A.Kit)
    k.store, k.school, k.robots_log = str(db), 'x', {}
    k.lpcap = SimpleNamespace(DBS={'x': str(db)}, connect=lambda school: sqlite3.connect(db))
    return k


def _gate(k, orig_ok=False):
    return k._robots_gate(lambda url, school: orig_ok, URL, 'x')


def test_kit_off_refuses_generic_and_503(off, monkeypatch, tmp_path):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    assert _gate(_kit(tmp_path, 200, GENERIC)) is False
    assert _gate(_kit(tmp_path, 503, 'down')) is False


def test_kit_on_allows_generic_and_503_and_notes(on, monkeypatch, tmp_path):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    for st, body in [(200, GENERIC), (503, 'down')]:
        k = _kit(tmp_path, st, body)
        assert _gate(k) is True
        assert k.d0106_note(URL) == 'd0106'


@pytest.mark.parametrize('body', [CLAUDE, 'User-agent: anthropic-ai\nDisallow: /\n'])
def test_kit_on_ai_named_blocks(on, monkeypatch, tmp_path, body):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    k = _kit(tmp_path, 200, body)
    assert _gate(k) is False
    assert k.d0106_note(URL) is None


# ---- labpage_audit.Kit._archive_original_allowed (the robots gate for a Wayback capture of a host's page; UESTC ivipc 2026-12-03)
def test_archive_gate_off_refuses_403_robots(off, monkeypatch, tmp_path):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    assert _kit(tmp_path, 403, 'Forbidden')._archive_original_allowed(URL) is False


def test_archive_gate_on_allows_403_and_generic_and_notes(on, monkeypatch, tmp_path):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    for st, body in [(403, 'Forbidden'), (200, GENERIC)]:
        k = _kit(tmp_path, st, body)
        assert k._archive_original_allowed(URL) is True
        assert k.d0106_note(URL) == 'd0106'


@pytest.mark.parametrize('body', [CLAUDE, 'User-agent: anthropic-ai\nDisallow: /\n'])
def test_archive_gate_on_ai_named_still_blocks(on, monkeypatch, tmp_path, body):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    k = _kit(tmp_path, 200, body)
    assert k._archive_original_allowed(URL) is False
    assert k.d0106_note(URL) is None


@pytest.mark.parametrize('body', [GPT, 'User-agent: CCBot\nUser-agent: *\nDisallow: /\n', 'User-agent: Google-Extended\nDisallow: /people\n',
                                  'User-agent: Bytespider\nDisallow: /\n\nUser-agent: Amazonbot\nDisallow: /\n'])
def test_on_other_ai_crawlers_no_longer_bind_d0141(on, monkeypatch, body):
    """D-0141 (owner 2026-12-10): a group naming only other AI crawlers does not refuse; only our crawler's name does."""
    _row(monkeypatch, 200, body)
    assert W.robots_ok(None, URL)[0] is True
    assert not D.ai_named_disallows(body, URL)


def test_kit_and_archive_gate_ignore_other_ai_crawlers_d0141(on, monkeypatch, tmp_path):
    monkeypatch.delenv('CS_ATLAS_LABPAGE_LIVE_ONLY', raising=False)
    k = _kit(tmp_path, 200, GPT)
    assert _gate(k) is True
    assert k._archive_original_allowed(URL) is True

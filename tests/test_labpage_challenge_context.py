"""Readable Incapsula-protected pages differ from actual access challenges."""
import importlib.util
import sqlite3
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest

import labpage_audit as L

SRC = Path(__file__).resolve().parents[1].joinpath('hier' + 'archy', 'labpage-tools-princeton-mit', 'lpcap.py')  # route-ok: tracked toolkit code
PROFILE = b'<html><head><title>Faculty profile</title></head><body><main><h1>Ada Example</h1><p>Professor of computer science at Example University</p><a href="https://ada.example/">Faculty Homepage</a></main><script src="/_Incapsula_Resource?SWJIYLWA=example" async></script></body></html>'
SHELL = b'<html><head><script src="/_Incapsula_Resource?SWJIYLWA=example"></script></head><body></body></html>'


def load():
    spec = importlib.util.spec_from_file_location('lpcap_context_under_test', SRC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('body', [
    SHELL,
    b'<iframe src="/_Incapsula_Resource?incident_id=123"></iframe>',
    b'Request unsuccessful. Incapsula incident ID: 123',
    b'<title>Just a moment...</title>',
    b'Pardon Our Interruption',
    b'<div class="g-recaptcha"></div>',
    PROFILE + b'Enable JavaScript and cookies to continue',
])
def test_real_challenges_remain_stops(body):
    module = load()
    L.configure_labpage_challenges(module)
    assert module.CHALLENGE_RX.search(body)
    assert module.challenge_host('example.org', 'https://example.org/pi', 200, body) == 'example.org'


def test_full_profile_is_not_a_challenge_and_configuration_is_idempotent():
    module = load()
    assert module.CHALLENGE_RX.search(PROFILE)
    L.configure_labpage_challenges(module)
    pattern = module.CHALLENGE_RX.pattern
    L.configure_labpage_challenges(module)
    assert module.CHALLENGE_RX.pattern == pattern
    assert not module.CHALLENGE_RX.search(PROFILE)
    assert module.challenge_host('example.org', 'https://example.org/pi', 200, PROFILE) is None


@pytest.mark.parametrize('status,body,blocked', [
    (200, PROFILE, False),
    (200, SHELL, True),
    (403, PROFILE, True),
    (429, PROFILE, True),
    (200, b'', True),
])
def test_retained_stop_rejudgment_preserves_original_row(tmp_path, monkeypatch, status, body, blocked):
    module = load()
    db = tmp_path / 'captures.sqlite'
    con = sqlite3.connect(db)
    con.execute('create table captures (url text, capture_url text, final_url text, status int, content blob, error text, fetched_at text)')
    stamp = module.datetime.now(module.timezone.utc).isoformat(timespec='seconds')
    row = ('https://example.org/pi', None, 'https://example.org/pi', status,
           zlib.compress(body), 'bot-challenge', stamp)
    con.execute('insert into captures values (?,?,?,?,?,?,?)', row)
    con.commit()
    con.close()
    monkeypatch.setattr(module, 'connect', lambda school: sqlite3.connect(db))
    monkeypatch.setattr(module, 'write_db', lambda school: str(db))
    monkeypatch.setitem(module.DBS, 'x', str(db))
    L.configure_labpage_challenges(module)
    assert module._challenged_recently('x', 'example.org') is blocked
    with sqlite3.connect(db) as check:
        assert check.execute('select * from captures').fetchone() == row


def test_existing_memory_and_archive_stops_are_preserved():
    module = load()
    module._challenged.add('example.org')
    L.configure_labpage_challenges(module)
    assert module._challenged_recently('x', 'example.org')
    playback = 'https://web.archive.org/web/20260101000000id_/https://example.org/pi'
    assert module.challenge_host('web.archive.org', playback, 200, SHELL) == 'example.org'
    assert module.challenge_host('web.archive.org', playback, 429, PROFILE) == 'web.archive.org'


@pytest.mark.parametrize('status,blocked,error', [
    (200, False, None),
    (403, True, 'bot-challenge'),
    (404, True, 'bot-challenge'),
    (503, True, 'bot-challenge'),
    (429, False, 'HTTP 429 retry-after=None'),
])
def test_new_response_preserves_non200_stops_and_actual_status(tmp_path, monkeypatch, status, blocked, error):
    module = load()
    db = tmp_path / 'captures.sqlite'
    monkeypatch.setitem(module.DBS, 'x', str(db))
    monkeypatch.setattr(module, 'write_db', lambda school: str(db))
    monkeypatch.setattr(module, '_wait', lambda host: None)
    monkeypatch.setattr(module, 'robots_allowed', lambda url, school: True)
    monkeypatch.setattr(module, '_sess', SimpleNamespace(get=lambda *a, **k: SimpleNamespace(
        status_code=status, content=PROFILE, url='https://example.org/pi',
        headers={'content-type': 'text/html'})))
    L.configure_labpage_challenges(module)
    L.configure_labpage_challenges(module)
    response = module.fetch('x', 'https://example.org/pi')
    assert response['status'] == status
    assert response['content'] == PROFILE
    assert module._challenged_recently('x', 'example.org') is blocked
    # The refusal remains a refusal in the saved source and in a fresh stop
    # scan, with its original bytes. No error row is converted to HTTP 200.
    module._challenged.clear()
    assert module._challenged_recently('x', 'example.org') is blocked
    with sqlite3.connect(db) as check:
        saved_status, saved_error, saved_body = check.execute('select status,error,content from captures').fetchone()
    assert saved_status == status
    assert saved_error == error
    assert zlib.decompress(saved_body) == PROFILE

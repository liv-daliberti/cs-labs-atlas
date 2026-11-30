"""Cooling sources defer work while all native request guards remain installed."""
from types import SimpleNamespace

import pytest

import collector_quality as C


def fixture_wrapper(left):
    calls = []

    class Client:
        def get_lock(self, host):
            calls.append(('lock', host))
            return 'native-lock', host

        def get(self, url):
            return b'body', url, 'text/plain'

    wrapper = SimpleNamespace(
        HT=SimpleNamespace(cooldown_left=lambda host: left.get(host, 0)),
        c=SimpleNamespace(PublicClient=Client, base=SimpleNamespace(validate_pdf=lambda raw, path: 1)),
    )
    return wrapper, calls


def test_cooling_source_is_deferred_before_acquiring_request_lock(monkeypatch):
    wrapper, calls = fixture_wrapper({'dspace.mit.edu': 300})
    monkeypatch.setenv('COLLECTOR_DEFER_COOLDOWN', '1')
    C.install(wrapper, SimpleNamespace())
    client = wrapper.c.PublicClient()
    with pytest.raises(RuntimeError, match='source_paused: dspace.mit.edu cooling down'):
        client.get_lock('dspace.mit.edu')
    assert calls == []
    # A healthy alternative source can still use the original native lock.
    assert client.get_lock('papers.example.edu') == ('native-lock', 'papers.example.edu')
    assert calls == [('lock', 'papers.example.edu')]


def test_no_opt_in_keeps_original_native_wait_policy(monkeypatch):
    wrapper, calls = fixture_wrapper({'dspace.mit.edu': 300})
    monkeypatch.delenv('COLLECTOR_DEFER_COOLDOWN', raising=False)
    C.install(wrapper, SimpleNamespace())
    assert wrapper.c.PublicClient().get_lock('dspace.mit.edu') == ('native-lock', 'dspace.mit.edu')
    assert calls == [('lock', 'dspace.mit.edu')]


def test_arxiv_alias_uses_existing_shared_cooldown_and_expiry():
    wrapper, _ = fixture_wrapper({'arxiv.org': 15})
    assert C.deferred_cooldown(wrapper, 'export.arxiv.org', {'COLLECTOR_DEFER_COOLDOWN': '1'})
    wrapper.HT.cooldown_left = lambda host: 0
    assert C.deferred_cooldown(wrapper, 'export.arxiv.org', {'COLLECTOR_DEFER_COOLDOWN': '1'}) is None


def test_wayback_hold_still_takes_precedence(monkeypatch):
    wrapper, calls = fixture_wrapper({'web.archive.org': 15})
    monkeypatch.setenv('COLLECTOR_DEFER_COOLDOWN', '1')
    monkeypatch.setenv('WAYBACK_HOLD', '1')
    C.install(wrapper, SimpleNamespace())
    with pytest.raises(RuntimeError, match='reserved for the project listing captures'):
        wrapper.c.PublicClient().get_lock('web.archive.org')
    assert calls == []

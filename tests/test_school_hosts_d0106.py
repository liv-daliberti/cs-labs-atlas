"""school_hosts under owner decision D-0106 (opt-in ATLAS_ROBOTS_D0106=1): an unreachable robots.txt or a generic disallow no longer makes a
use = live host inconsistent (the probe still runs and a challenge still fails); a robots group naming an AI crawler still does."""
import json
import pytest
import school_hosts as H


def run(monkeypatch, tmp_path, robots, probe_status=200, d0106=True):
    if d0106:
        monkeypatch.setenv('ATLAS_ROBOTS_D0106', '1')
    else:
        monkeypatch.delenv('ATLAS_ROBOTS_D0106', raising=False)
    cfg = {'hosts': [{'host': 'staff.example.edu', 'use': 'live', 'purpose': 'x', 'probe': 'https://staff.example.edu/~a/'}]}
    monkeypatch.setattr(H.S, 'get', lambda key: cfg)
    monkeypatch.setattr(H.W, 'con', lambda key: type('C', (), {'execute': lambda self, *a, **k: type('R', (), {'fetchone': lambda s: None})()})())
    monkeypatch.setattr(H.W, 'robots_row', lambda c, host, refresh=False: robots)
    probes = []
    monkeypatch.setattr(H.W, 'live', lambda c, url, refresh=False: (probes.append(url) or (probe_status, 'sha', [])))
    out = tmp_path / 'hosts.json'
    monkeypatch.setattr(H.P, 'data_w', lambda name, key: out)
    ok = H.main('x')
    return ok, json.loads(out.read_text())['hosts'][0], probes


@pytest.mark.parametrize('robots', [(-1, ''), (503, 'oops'), (200, 'User-agent: *\nDisallow: /\n')])
def test_unreachable_or_generic_robots_is_consistent_under_d0106(monkeypatch, tmp_path, robots):
    ok, row, probes = run(monkeypatch, tmp_path, robots)
    assert ok is True and row['consistent'] is True and row['robots'] == 'allowed' and row['robots_note'] == 'd0106'
    assert probes == ['https://staff.example.edu/~a/'] and row['probe_result'] == 'ok'


def test_switch_off_keeps_the_strict_verdict(monkeypatch, tmp_path):
    ok, row, probes = run(monkeypatch, tmp_path, (-1, ''), d0106=False)
    assert ok is False and row['robots'] == 'unreachable' and 'robots_note' not in row and probes == []


@pytest.mark.parametrize('body', ['User-agent: ClaudeBot\nDisallow: /\n', 'User-agent: anthropic-ai\nDisallow: /\n'])
def test_ai_named_disallow_still_fails(monkeypatch, tmp_path, body):
    ok, row, probes = run(monkeypatch, tmp_path, (200, body))
    assert ok is False and row['robots'] != 'allowed' and probes == []


def test_challenge_probe_still_fails_under_d0106(monkeypatch, tmp_path):
    ok, row, _ = run(monkeypatch, tmp_path, (-1, ''), probe_status=999)
    assert ok is False and row['probe_result'] == 'challenge'


def test_other_ai_crawler_group_no_longer_fails_d0141(monkeypatch, tmp_path):
    """D-0141 (owner 2026-12-10): a group naming only another AI crawler (GPTBot) does not bind this project."""
    ok, row, _ = run(monkeypatch, tmp_path, (200, 'User-agent: GPTBot\nDisallow: /\n'))
    assert row['robots'] == 'allowed'

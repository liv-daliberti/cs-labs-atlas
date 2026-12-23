import copy
import json
from types import SimpleNamespace

import pytest

import school_hosts as H


@pytest.fixture
def registry(tmp_path, monkeypatch):
    path = H.P.data('hosts.json', 'cambridge', root=tmp_path)
    assert path.resolve().is_relative_to(tmp_path.resolve())
    path.parent.mkdir(parents=True, exist_ok=True)
    cfg = {'hosts': [
        dict(host='unchanged.example', use='live', purpose='Existing owned source', probe='https://unchanged.example/people/'),
        dict(host='selected.example', use='live', purpose='New owned source', probe='https://selected.example/people/'),
    ]}

    def verdict(spec):
        return dict(**spec, robots='allowed', robots_status=200, crawl_delay=None, probe_result='ok',
                    blocked=None, consistent=True, problems=[], checked_at='2026-11-15T12:00:00',
                    retained_extra={'original_receipt': 'do not replace'})

    previous = dict(school='cambridge', hosts=[verdict(spec) for spec in cfg['hosts']], gate=True,
                    retained_top_level='original registry provenance')
    path.write_text(json.dumps(previous))
    calls = []

    def connect(key):
        calls.append(('connect', key))
        return SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchone=lambda: None))

    def robots(connection, host, **kwargs):
        calls.append(('robots', host, kwargs))
        return 200, 'User-agent: *\nAllow: /\n'

    def live(connection, url, **kwargs):
        calls.append(('live', url, kwargs))
        return 200, b'actual cached probe body'

    monkeypatch.setattr(H.S, 'get', lambda key: cfg)
    monkeypatch.setattr(H.P, 'data', lambda name, key: path)
    monkeypatch.setattr(H.P, 'data_w', lambda name, key: path)
    monkeypatch.setattr(H.W, 'con', connect)
    monkeypatch.setattr(H.W, 'robots_row', robots)
    monkeypatch.setattr(H.W, 'robots_decision', lambda *args: (True, True, None))
    monkeypatch.setattr(H.W, 'live', live)
    monkeypatch.setattr(H.W, '_blocked', set())
    monkeypatch.setattr(H.time, 'strftime', lambda fmt: 'fresh-selected-check')
    return SimpleNamespace(path=path, cfg=cfg, previous=previous, calls=calls)


def test_subset_contacts_only_selected_and_preserves_entire_other_row(registry):
    before = copy.deepcopy(registry.previous)
    assert H.main('cambridge', hosts=['selected.example'])
    after = json.loads(registry.path.read_text())
    assert after['hosts'][0] == before['hosts'][0]
    assert after['hosts'][1]['checked_at'] == 'fresh-selected-check'
    assert after['retained_top_level'] == before['retained_top_level']
    assert after['gate'] is True
    assert [(c[0], c[1]) for c in registry.calls if c[0] != 'connect'] == [
        ('robots', 'selected.example'), ('live', 'https://selected.example/people/'),
    ]


def test_default_full_sweep_rechecks_every_host_without_requiring_previous_rows(registry):
    registry.path.unlink()
    assert H.main('cambridge')
    after = json.loads(registry.path.read_text())
    assert [c[1] for c in registry.calls if c[0] == 'robots'] == ['unchanged.example', 'selected.example']
    assert all(row['checked_at'] == 'fresh-selected-check' for row in after['hosts'])


@pytest.mark.parametrize('hosts', [['not-in-charter.example'], ['selected.example', 'selected.example'], [], 'selected.example'])
def test_invalid_subset_fails_before_requests_or_output_changes(registry, hosts):
    before = registry.path.read_bytes()
    with pytest.raises(ValueError):
        H.main('cambridge', hosts=hosts)
    assert registry.calls == []
    assert registry.path.read_bytes() == before


def test_subset_requires_existing_registry(registry):
    registry.path.unlink()
    with pytest.raises(ValueError, match='existing complete'):
        H.main('cambridge', hosts=['selected.example'])
    assert registry.calls == []
    assert not registry.path.exists()


def test_subset_rejects_missing_unselected_host_before_requests(registry):
    registry.previous['hosts'].pop(0)
    registry.path.write_text(json.dumps(registry.previous))
    before = registry.path.read_bytes()
    with pytest.raises(ValueError, match='incomplete unselected'):
        H.main('cambridge', hosts=['selected.example'])
    assert registry.calls == []
    assert registry.path.read_bytes() == before


@pytest.mark.parametrize('field', ['robots', 'robots_status', 'crawl_delay', 'probe_result', 'blocked',
                                  'consistent', 'problems', 'checked_at'])
def test_subset_rejects_incomplete_unselected_verdict(registry, field):
    del registry.previous['hosts'][0][field]
    registry.path.write_text(json.dumps(registry.previous))
    before = registry.path.read_bytes()
    with pytest.raises(ValueError, match='incomplete unselected'):
        H.main('cambridge', hosts=['selected.example'])
    assert registry.calls == []
    assert registry.path.read_bytes() == before


@pytest.mark.parametrize('field,value', [('use', 'wayback-only'), ('probe', 'https://unchanged.example/new/'),
                                       ('purpose', 'A different collection purpose')])
def test_unselected_configuration_drift_requires_its_own_refresh(registry, field, value):
    registry.cfg['hosts'][0][field] = value
    before = registry.path.read_bytes()
    with pytest.raises(ValueError, match='configuration changed'):
        H.main('cambridge', hosts=['selected.example'])
    assert registry.calls == []
    assert registry.path.read_bytes() == before


def test_subset_appends_new_selected_host_and_keeps_old_checked_at(registry):
    registry.previous['hosts'].pop()
    registry.path.write_text(json.dumps(registry.previous))
    assert H.main('cambridge', hosts=['selected.example'])
    after = json.loads(registry.path.read_text())
    assert after['hosts'][0] == registry.previous['hosts'][0]
    assert after['hosts'][1]['host'] == 'selected.example'
    assert after['hosts'][1]['probe_result'] == 'ok'


def test_unselected_failed_verdict_stays_failed_without_any_request_to_it(registry):
    registry.previous['hosts'][0].update(consistent=False, problems=['existing unresolved source failure'])
    registry.path.write_text(json.dumps(registry.previous))
    assert not H.main('cambridge', hosts=['selected.example'])
    after = json.loads(registry.path.read_text())
    assert after['hosts'][0] == registry.previous['hosts'][0]
    assert after['gate'] is False
    assert [c[1] for c in registry.calls if c[0] == 'robots'] == ['selected.example']


def test_selected_denial_is_not_changed_to_a_passing_probe(registry, monkeypatch):
    monkeypatch.setattr(H.W, 'live', lambda *args, **kwargs: (403, b'actual saved denial'))
    assert not H.main('cambridge', hosts=['selected.example'])
    after = json.loads(registry.path.read_text())
    assert after['hosts'][0] == registry.previous['hosts'][0]
    assert after['hosts'][1]['probe_result'] == 'http 403'
    assert after['hosts'][1]['consistent'] is False
    assert after['gate'] is False


def test_duplicate_saved_host_rows_are_not_silently_collapsed(registry):
    registry.previous['hosts'].append(copy.deepcopy(registry.previous['hosts'][0]))
    registry.path.write_text(json.dumps(registry.previous))
    before = registry.path.read_bytes()
    with pytest.raises(ValueError, match='Duplicate existing'):
        H.main('cambridge', hosts=['selected.example'])
    assert registry.calls == []
    assert registry.path.read_bytes() == before


def test_cli_repeated_host_selectors_and_default_full_sweep(monkeypatch):
    calls = []
    monkeypatch.setattr(H, 'main', lambda key, **kwargs: calls.append((key, kwargs)) or True)
    assert H.cli(['cambridge', '--refresh', '--host', 'one.example', '--host', 'two.example']) == 0
    assert H.cli(['cambridge']) == 0
    assert calls == [('cambridge', dict(refresh=True, hosts=['one.example', 'two.example'])),
                     ('cambridge', dict(refresh=False, hosts=None))]

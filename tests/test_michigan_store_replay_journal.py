"""A failed API replay retains its exact progress and cannot silently restart."""
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
from types import SimpleNamespace

import pytest


@pytest.fixture
def driver(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('CS_ATLAS_TOOLS', str(root / 'tools'))
    return runpy.run_path(str(root / 'reports/schools/michigan-stage5-close-20261209/apply_store_plan.py'))


@pytest.fixture
def replay(tmp_path, monkeypatch, driver):
    path = tmp_path / 'receipt.journal.jsonl'
    calls = []
    plan = dict(scientific_operations_sha256='a' * 64, new_layers=[], decided_by='author',
        independent_source_review=dict(reviewer='independent'), operations=[dict(layer='reviewed.json',
            entry_key=name, before_id=index, record=dict(name=name), source='source', note='reviewed')
            for index, name in enumerate(['First Person', 'Second Person'])])

    def record(school, layer, row, **kwargs):
        # The intent must already be readable before the API starts its write.
        assert json.loads(path.read_text().splitlines()[-1])['event'] == 'operation_intent'
        calls.append(row['name'])
        if row['name'] == 'Second Person' and 'fail' in calls:
            raise RuntimeError('injected second-write failure')
        return kwargs['supersede']

    api = SimpleNamespace(record=record, shared_of=lambda school: 'store',
        sync=lambda *args: calls.append('school_sync'),
        sync_shared=lambda *args: calls.append('shared_sync'), check_view=lambda *a, **kw: [])
    fn = driver['replay_operations']
    monkeypatch.setitem(fn.__globals__, 'E', api)
    return fn, plan, path, calls, api


def test_partial_failure_preserves_completed_ids_and_refuses_automatic_retry(replay):
    fn, plan, path, calls, _ = replay
    calls.append('fail')
    with pytest.raises(RuntimeError, match='second-write'):
        fn(plan, '/stores', '/view', path)
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows[-1]['event'] == 'failed'
    assert rows[-1]['completed_operations'] == [dict(layer='reviewed.json', entry_key='First Person',
        superseded_id=0, evidence_id=0)]
    assert 'school_sync' not in calls and 'shared_sync' not in calls
    original_calls = calls[:]
    with pytest.raises(FileExistsError):
        fn(plan, '/stores', '/view', path)
    assert calls == original_calls


def test_shared_export_is_synced_before_replay_is_certified(replay):
    fn, plan, path, calls, api = replay

    def check(*args, **kwargs):
        assert calls[-2:] == ['school_sync', 'shared_sync']
        return []

    api.check_view = check
    result = fn(plan, '/stores', '/view', path)
    assert len(result) == 2
    assert json.loads(path.read_text().splitlines()[-1]) == dict(event='replay_complete', completed_operations=2)


def test_failed_view_readback_keeps_all_committed_operation_ids(replay):
    fn, plan, path, _, api = replay
    api.check_view = lambda *a, **kw: ['shared export differs']
    with pytest.raises(AssertionError):
        fn(plan, '/stores', '/view', path)
    last = json.loads(path.read_text().splitlines()[-1])
    assert last['event'] == 'failed' and len(last['completed_operations']) == 2


def test_sqlite_backup_is_consistent_and_cannot_overwrite_a_previous_backup(tmp_path, driver):
    source, backup = tmp_path / 'source.sqlite', tmp_path / 'before.sqlite'
    with sqlite3.connect(source) as db:
        db.execute('CREATE TABLE evidence (person TEXT)')
        db.execute('INSERT INTO evidence VALUES (?)', ('Preserved Person',))
    result = driver['backup_store'](source, backup)
    assert result['sha256'] == hashlib.sha256(backup.read_bytes()).hexdigest()
    with sqlite3.connect(backup) as db:
        assert db.execute('SELECT * FROM evidence').fetchall() == [('Preserved Person',)]
    original = backup.read_bytes()
    with pytest.raises(FileExistsError):
        driver['backup_store'](source, backup)
    assert backup.read_bytes() == original

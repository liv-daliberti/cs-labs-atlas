"""Completed metadata lookups must not traverse the shared cache."""
import json
import sqlite3
import zlib

import ftp_common as F


class Cache:
    def __init__(self, lines=None):
        self.lines = lines

    def __truediv__(self, name):
        assert name == 'openalex_works.jsonl'
        return self

    def exists(self):
        return True

    def open(self):
        assert self.lines is not None, 'an unnecessary shared-cache read'
        return self.lines()


def native_store(path, rows):
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE works(id TEXT PRIMARY KEY, body BLOB)')
        db.executemany('INSERT INTO works VALUES (?, ?)', [
            (key, zlib.compress(json.dumps(body).encode())) for key, body in rows.items()])
    return path


def test_empty_request_does_not_open_any_store(monkeypatch):
    def unexpected(*args):
        raise AssertionError('empty lookup opened a store')
    monkeypatch.setattr(F, 'snapshot_bodies', unexpected)
    monkeypatch.setattr(F, 'oa_store', unexpected)
    assert F.oa_bodies('rice', []) == {}


def test_snapshot_completion_skips_other_stores(monkeypatch):
    row = {'id': 'W1', 'source': 'snapshot'}
    monkeypatch.setattr(F, 'snapshot_bodies', lambda ids: {'W1': row})
    def unexpected(*args):
        raise AssertionError('completed snapshot lookup opened another store')
    monkeypatch.setattr(F, 'oa_store', unexpected)
    assert F.oa_bodies('rice', ['W1']) == {'W1': row}


def test_native_completion_does_not_open_shared_cache(monkeypatch, tmp_path):
    row = {'id': 'W2', 'source': 'native'}
    store = native_store(tmp_path / 'works.sqlite', {'W2': row})
    monkeypatch.setattr(F, 'snapshot_bodies', lambda ids: {})
    monkeypatch.setattr(F, 'oa_store', lambda school: store)
    monkeypatch.setattr(F.P, 'FT_RAW', Cache())
    assert F.oa_bodies('rice', ['W2']) == {'W2': row}


def test_cache_stops_at_completion_and_preserves_source_priority(monkeypatch, tmp_path):
    snapshot = {'id': 'W1', 'source': 'snapshot'}
    native = {'id': 'W2', 'source': 'native'}
    cached = {'id': 'W3', 'source': 'first-cache-version'}
    store = native_store(tmp_path / 'works.sqlite', {
        'W1': {'id': 'W1', 'source': 'native'}, 'W2': native})
    monkeypatch.setattr(F, 'snapshot_bodies', lambda ids: {'W1': snapshot})
    monkeypatch.setattr(F, 'oa_store', lambda school: store)
    def lines():
        yield json.dumps({'id': 'W1', 'body': {'source': 'cache'}})
        yield json.dumps({'id': 'W2', 'body': {'source': 'cache'}})
        yield json.dumps({'id': 'W3', 'body': cached})
        raise AssertionError('lookup read past completion')
    monkeypatch.setattr(F.P, 'FT_RAW', Cache(lines))
    assert F.oa_bodies('rice', ['W1', 'W2', 'W3']) == {
        'W1': snapshot, 'W2': native, 'W3': cached}


def test_invalid_native_record_still_falls_back_to_cache(monkeypatch, tmp_path):
    store = native_store(tmp_path / 'works.sqlite', {})
    with sqlite3.connect(store) as db:
        db.execute('INSERT INTO works VALUES (?, ?)', ('W4', b'broken-zlib'))
    row = {'id': 'W4', 'source': 'cache'}
    monkeypatch.setattr(F, 'snapshot_bodies', lambda ids: {})
    monkeypatch.setattr(F, 'oa_store', lambda school: store)
    monkeypatch.setattr(F.P, 'FT_RAW', Cache(lambda: iter([
        json.dumps({'id': 'W4', 'body': row})])))
    assert F.oa_bodies('rice', ['W4']) == {'W4': row}

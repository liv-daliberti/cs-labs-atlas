"""Logged metadata removal must not remove decisions or rewrite unrelated state."""
import copy
import json
import sqlite3
from contextlib import closing

import pytest

import atlas_paths as P
import evidence_store as E


@pytest.fixture
def metadata_store(tmp_path, monkeypatch):
    monkeypatch.setattr(E.S, 'keys', lambda: ['aa'])
    root = tmp_path / 'code'
    own = P.data('labpage-additions.json', 'aa', root=root, layout='split').parent
    own.mkdir(parents=True)
    doc = {'school': 'aa', 'recall_proposal': {'legacy': True},
           'students': [{'name': 'Student', 'pi': 'PI'}],
           'nullable': None, 'papers': [{'title': 'Paper', 'pi': 'PI'}],
           'status': 'unchanged'}
    files = {'labpage-additions.json': doc,
             'labpage-acceptance.json': {'school': 'aa', 'students': {'accepted': False}},
             'census-additions.json': [{'name': 'PI'}],
             'census-overrides-school.json': {'_note': 'retained', 'PI': {'aliases': ['P I']}}}
    for name, value in files.items():
        (own / name).write_text(json.dumps(value, indent=1) + '\n')
    (own / 'broken.json').write_text('{"invalid":')
    shared = P.data('student-corrections.json', root=root, layout='split').parent
    shared.mkdir()
    (shared / 'student-corrections.json').write_text(json.dumps([
        {'school': 'aa', 'pi': 'PI', 'student': 'Student', 'action': 'drop'}]) + '\n')
    stores = tmp_path / 'stores'
    E.import_all(['aa'], dest=stores, root=root, log=lambda *_: None)
    monkeypatch.setattr(E, 'source_of', lambda school: 'store' if school == 'aa' else 'json')
    return stores, doc, root


def snapshot(stores):
    with closing(sqlite3.connect(E.store_path('aa', stores))) as con:
        con.row_factory = sqlite3.Row
        names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {name: [dict(row) for row in con.execute('SELECT * FROM "' + name + '"')]
                for name in names}


def remove(stores, key, layer='labpage-additions.json', **overrides):
    kwargs = dict(source='file:independent-review', decided_by='owner',
                  reviewed_by='distinct-reviewer', note='Remove obsolete metadata only',
                  stores_dir=stores)
    kwargs.update(overrides)
    return E.remove_meta('aa', layer, key, **kwargs)


def test_remove_existing_metadata_conserves_decisions_layout_and_logs(metadata_store):
    stores, doc, root = metadata_store
    before = snapshot(stores)
    assert remove(stores, 'recall_proposal') == {'legacy': True}
    after = snapshot(stores)
    for name in before.keys() - {'layer', 'meta_log', 'sqlite_sequence'}:
        assert after[name] == before[name]
    old_layers = {r['layer_id']: r for r in before['layer']}
    new_layers = {r['layer_id']: r for r in after['layer']}
    assert old_layers.keys() == new_layers.keys()
    for ident, old in old_layers.items():
        new = new_layers[ident]
        if old['name'] != 'labpage-additions.json':
            assert new == old
            continue
        expected_skeleton = json.loads(old['skeleton'])
        expected_skeleton.pop('recall_proposal')
        assert json.loads(new['skeleton']) == expected_skeleton
        assert json.loads(new['key_order']) == [key for key in json.loads(old['key_order']) if key != 'recall_proposal']
        assert {k: v for k, v in new.items() if k not in {'skeleton', 'key_order', 'sha256', 'nbytes'}} == {
            k: v for k, v in old.items() if k not in {'skeleton', 'key_order', 'sha256', 'nbytes'}}
        layers = E.load_layers([E.store_path('aa', stores)])
        rendered = E.render(layers['labpage-additions.json'])
        expected_doc = copy.deepcopy(doc)
        expected_doc.pop('recall_proposal')
        assert json.loads(rendered) == expected_doc
        assert list(json.loads(rendered)) == [key for key in doc if key != 'recall_proposal']
        assert new['sha256'] == E.sha(rendered)
        assert new['nbytes'] == len(rendered.encode())
    assert after['meta_log'][:-1] == before['meta_log']
    if 'sqlite_sequence' in before:
        old_sequences = {r['name']: r['seq'] for r in before['sqlite_sequence']}
        new_sequences = {r['name']: r['seq'] for r in after['sqlite_sequence']}
        assert {k: v for k, v in old_sequences.items() if k != 'meta_log'} == {
            k: v for k, v in new_sequences.items() if k != 'meta_log'}
        assert new_sequences['meta_log'] == old_sequences.get('meta_log', 0) + 1
    log = after['meta_log'][-1]
    assert (log['layer'], log['meta_key'], log['decided_by'], log['reviewed_by'], log['source'], log['note']) == (
        'labpage-additions.json', 'recall_proposal', 'owner', 'distinct-reviewer',
        'file:independent-review', 'Remove obsolete metadata only')
    assert json.loads(log['old_value']) == {'legacy': True}
    assert log['new_value'] == 'null'
    assert E.sync('aa', root, stores) == ['labpage-additions.json']
    assert E.check_view('aa', root, stores) == []


def test_existing_null_is_removable_but_missing_key_is_not_a_logged_noop(metadata_store):
    stores, _, _ = metadata_store
    assert remove(stores, 'nullable') is None
    assert snapshot(stores)['meta_log'][-1]['old_value'] == 'null'
    before = snapshot(stores)
    with pytest.raises(E.SourceOfTruth, match='absent'):
        remove(stores, 'nullable')
    assert snapshot(stores) == before


@pytest.mark.parametrize(('layer', 'key'), [
    ('labpage-additions.json', 'students'),
    ('census-additions.json', 'anything'),
    ('labpage-acceptance.json', 'school'),
    ('census-overrides-school.json', 'PI'),
    ('broken.json', 'invalid'),
    ('student-corrections.json', 'anything'),
    ('nonexistent.json', 'anything'),
])
def test_refuses_decisions_shared_nonmetadata_and_unknown_layers_without_writes(metadata_store, layer, key):
    stores, _, _ = metadata_store
    before = snapshot(stores)
    with pytest.raises(E.SourceOfTruth):
        remove(stores, key, layer)
    assert snapshot(stores) == before


@pytest.mark.parametrize('overrides', [{'source': ''}, {'decided_by': ''}, {'note': ''}])
def test_removal_requires_source_owner_and_reason(metadata_store, overrides):
    stores, _, _ = metadata_store
    before = snapshot(stores)
    with pytest.raises(E.SourceOfTruth):
        remove(stores, 'recall_proposal', **overrides)
    assert snapshot(stores) == before


def test_json_school_is_refused(metadata_store):
    stores, _, _ = metadata_store
    before = snapshot(stores)
    with pytest.raises(E.SourceOfTruth, match='not store-sourced'):
        E.remove_meta('bb', 'labpage-additions.json', 'school', source='s',
                      decided_by='d', note='n', stores_dir=stores)
    assert snapshot(stores) == before


def test_unordered_skeleton_and_allowed_root_map_metadata(metadata_store):
    stores, _, _ = metadata_store
    with closing(sqlite3.connect(E.store_path('aa', stores))) as con:
        con.execute("UPDATE layer SET key_order=NULL WHERE name='labpage-additions.json'")
        con.commit()
    assert remove(stores, 'recall_proposal') == {'legacy': True}
    layer = next(r for r in snapshot(stores)['layer'] if r['name'] == 'labpage-additions.json')
    assert layer['key_order'] is None
    before = snapshot(stores)['evidence']
    assert remove(stores, '_note', 'census-overrides-school.json') == 'retained'
    layers = E.load_layers([E.store_path('aa', stores)])
    assert json.loads(E.render(layers['census-overrides-school.json'])) == {'PI': {'aliases': ['P I']}}
    assert snapshot(stores)['evidence'] == before


def test_render_failure_rolls_back_metadata_order_log_and_hash(metadata_store, monkeypatch):
    stores, _, _ = metadata_store
    before = snapshot(stores)
    def fail(_):
        raise RuntimeError('render failed')
    monkeypatch.setattr(E, 'render', fail)
    with pytest.raises(RuntimeError, match='render failed'):
        remove(stores, 'recall_proposal')
    assert snapshot(stores) == before


def test_cli_remove_meta_uses_api_and_normal_sync(metadata_store):
    stores, _, root = metadata_store
    assert E.main(['remove-meta', 'aa', '--layer', 'labpage-additions.json',
                   '--key', 'recall_proposal', '--source', 'file:review',
                   '--decided-by', 'owner', '--reviewed-by', 'reviewer',
                   '--note', 'obsolete', '--store-dir', str(stores), '--root', str(root)]) == 0
    assert 'recall_proposal' not in json.loads((root / 'hierarchy/aa/reviewed/labpage-additions.json').read_text())
    assert E.check_view('aa', root, stores) == []

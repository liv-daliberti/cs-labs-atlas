"""Delivery must stop before writes on stale inputs or failed independent audits."""
import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def delivery(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('CS_ATLAS_TOOLS', str(root / 'tools'))
    path = root / 'reports/schools/michigan-stage5-close-20261209/promote_native.py'
    spec = importlib.util.spec_from_file_location('michigan_delivery_guards_fixture', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def passed_audit():
    return dict(school='michigan', worker='source-worker', workers=['source-worker', 'prior-worker'],
                reviewer='independent-reviewer', n=50, seed='fixed-seed',
                population={'PI A': 'old-fingerprint', 'PI B': 'unchanged'},
                sample=['PI A', 'PI B'],
                verdicts=[dict(name=name, verdict='pass') for name in ['PI A', 'PI B']])


def test_audit_rejects_changed_population_even_when_every_sample_passed(delivery):
    doc = passed_audit()
    delivery.audit_document('excluded', doc, dict(doc['population']))
    changed = dict(doc['population'], **{'PI A': 'new-fingerprint'})
    with pytest.raises(AssertionError, match='Stale audit population'):
        delivery.audit_document('excluded', doc, changed)


def test_exclusion_reviewer_must_be_independent_of_every_prior_author(delivery):
    doc = passed_audit()
    doc['workers'].append(doc['reviewer'])
    with pytest.raises(AssertionError):
        delivery.audit_document('excluded', doc, doc['population'])


def test_output_batch_checks_all_sources_before_staging_any_file(delivery, tmp_path):
    out = tmp_path / 'delivery'
    out.mkdir()
    rows = []
    for name in ('first', 'second'):
        src, dst = tmp_path / (name + '-source'), tmp_path / (name + '-canonical')
        src.write_text('new-' + name)
        dst.write_text('old-' + name)
        rows.append(dict(name=name, source=str(src), destination=str(dst),
                         before=delivery.C.fingerprint(dst), after=delivery.C.fingerprint(src)))
    Path(rows[1]['source']).write_text('changed-after-review')
    with pytest.raises(AssertionError, match='Source changed'):
        delivery.stage_rows(rows, out, '.pending')
    assert not (out / 'before').exists()
    for row in rows:
        assert Path(row['destination']).read_text() == 'old-' + row['name']
        assert not Path(row['destination'] + '.pending').exists()


def test_manifest_aliases_cannot_install_conflicting_outputs(delivery, tmp_path):
    destination = str(tmp_path / 'canonical')
    rows = [dict(name='one', destination=destination, source='source-one', before=None, after='one'),
            dict(name='two', destination=destination, source='source-two', before=None, after='two')]
    with pytest.raises(AssertionError):
        delivery.unique_rows(rows)


def test_canonical_readback_accepts_stock_findings_tuple(delivery, monkeypatch):
    monkeypatch.setattr(delivery.G, 'evaluate', lambda *args: dict(gate='pass', items=[], waived_items=[]))
    monkeypatch.setattr(delivery.SA, 'findings', lambda key, cls: ([], {'rows': 50}))
    result = delivery.canonical_readback()
    assert set(result['gates']) == set(map(str, range(6)))
    assert result['audit_counts']['identity'] == {'rows': 50}


def test_released_school_gate_pass_cannot_hide_stale_identity_audit(delivery, monkeypatch):
    monkeypatch.setattr(delivery.G, 'evaluate', lambda *args: dict(gate='pass', items=[], waived_items=[]))
    monkeypatch.setattr(delivery.SA, 'findings', lambda key, cls:
                        (['identity audit stale'], {'rows': 50}) if cls == 'identity' else ([], {'rows': 50}))
    with pytest.raises(AssertionError, match='identity audit stale'):
        delivery.canonical_readback()


@pytest.mark.parametrize(('verdict', 'message'), [
    ('pending', 'Final independent review is not accepted'),
    ('pass', 'Canonical promotion is not approved'),
])
def test_pending_approval_cannot_reach_the_evidence_store(delivery, monkeypatch, tmp_path, verdict, message):
    monkeypatch.delenv('CS_ATLAS_EVIDENCE_DIR', raising=False)
    monkeypatch.setattr(delivery.P, 'overlay_main', lambda: None)
    monkeypatch.setattr(delivery.E, '__file__', str(delivery.SOURCE / 'tools/evidence_store.py'))
    def unexpected_store_access(*args, **kwargs):
        raise AssertionError('Evidence store was reached before final approval')
    monkeypatch.setattr(delivery.E, 'store_path', unexpected_store_access)
    path = tmp_path / 'review.json'
    path.write_text(json.dumps(dict(school='michigan', verdict=verdict,
                                   canonical_promotion_approved=False,
                                   all_valid_prior_facts_preserved=False)))
    with pytest.raises(AssertionError, match=message):
        delivery.preflight(tmp_path / 'candidate', path, delivery.sha(path), delivery.SOURCE)

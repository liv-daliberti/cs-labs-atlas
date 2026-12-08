"""Only admitted PI/source links may reach canonical recovery inputs."""
import gzip
import hashlib
import json

import pytest

import cv50_integrate as I


def test_qualified_inputs_are_bound_to_the_audited_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(I.R, 'OUT', tmp_path)
    root = tmp_path / 'qualified-inputs'
    files = {}
    for kind in ('dblp', 'labpage'):
        file = I.P.data(kind + '-recovered.jsonl.gz', 'mit', root=root, layout='flat')
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(gzip.compress(b''))
        files['mit/' + kind] = dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(), rows=0)
    (root / 'qualification.json').write_text(json.dumps({'files': files}))
    assert I.qualified_inputs('mit') == {'dblp': [], 'labpage': []}
    file.write_bytes(gzip.compress(b'{"pi":"Other PI"}\n'))
    with pytest.raises(ValueError, match='Qualified recovery input changed'):
        I.qualified_inputs('mit')


def test_package_validation_loads_the_actual_snapshot_schema(tmp_path):
    (tmp_path / 'pis.json').write_text('[{}]')
    with pytest.raises(ValueError, match='pis.json'):
        I.validate_package('mit', tmp_path)


def test_finalize_rejects_an_unpublished_native_build(tmp_path):
    with pytest.raises(ValueError, match='No completed native publication checkpoint'):
        I.published_checkpoint('mit', tmp_path)


def test_finalize_rejects_partial_package_publication(tmp_path, monkeypatch):
    built = tmp_path / 'current-build' / 'mit'
    built.mkdir(parents=True)
    (built / 'report.json').write_text('{}')
    (tmp_path / 'added-papers.jsonl.gz').write_bytes(gzip.compress(b''))
    (built / 'pis.json').write_text('[]')
    current = tmp_path / 'current'
    current.write_text('[{"different":true}]')
    monkeypatch.setattr(I.P, 'data', lambda *a, **kw: current)
    with pytest.raises(ValueError, match='not completely published'):
        I.published_checkpoint('mit', tmp_path)


def test_merge_preserves_existing_evidence_and_is_idempotent():
    old = dict(pi='PI', dblp_key='conf/example/Old', evidence={'original': True})
    changed = dict(old, evidence={'replacement': True})
    new = dict(pi='PI', dblp_key='conf/example/New', evidence={'primary': True})
    merged, inserted = I.merge([old], [changed, new, new], 'dblp_key')
    assert merged == [old, new]
    assert inserted == [new]
    assert old['evidence'] == {'original': True}
    assert I.merge(merged, [new], 'dblp_key') == (merged, [])


def test_admission_is_bound_to_the_pi_and_all_retained_editions(tmp_path, monkeypatch):
    monkeypatch.setattr(I.R, 'OUT', tmp_path)
    directory = tmp_path / 'native' / 'mit'
    directory.mkdir(parents=True)
    addition = dict(pi='Right PI', oa='https://openalex.org/W1', editions=[{'oa': 'https://dblp.org/rec/conf/test/Paper24'}])
    (directory / 'admitted-additions.jsonl.gz').write_bytes(gzip.compress((json.dumps(addition) + '\n').encode()))
    proposed = [dict(pi=pi, dblp_key='conf/test/Paper24', evidence={}) for pi in ('Right PI', 'Other PI')]
    db = tmp_path / 'dblp.gz'
    db.write_bytes(gzip.compress(''.join(json.dumps(r) + '\n' for r in proposed).encode()))
    missing = tmp_path / 'missing.gz'
    monkeypatch.setattr(I.P, 'data', lambda name, *a, **kw: db if name.startswith('dblp-') else missing)
    assert I.admitted_inputs('mit') == {'dblp': proposed[:1], 'labpage': []}


def test_unmapped_admission_cannot_be_published(tmp_path, monkeypatch):
    monkeypatch.setattr(I.R, 'OUT', tmp_path)
    directory = tmp_path / 'native' / 'mit'
    directory.mkdir(parents=True)
    (directory / 'admitted-additions.jsonl.gz').write_bytes(gzip.compress(b'{"pi":"PI","oa":"https://openalex.org/W1"}\n'))
    monkeypatch.setattr(I.P, 'data', lambda *a, **kw: tmp_path / 'absent.gz')
    with pytest.raises(ValueError, match='exact proposed source identifier'):
        I.admitted_inputs('mit')

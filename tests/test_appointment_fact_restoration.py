"""A restoration cannot weaken a current decision or manufacture its source quote."""
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def case(tmp_path, monkeypatch):
    repository = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('CS_ATLAS_TOOLS', str(repository / 'tools'))
    script = repository / 'reports/papers/madison-usc-nanjing-20261209/restore_usc_periods.py'
    spec = importlib.util.spec_from_file_location('_period_restore_test', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / 'madison-usc-nanjing-20261209'
    private = root / 'private-usc'
    private.mkdir(parents=True)
    target, branch, old = private / 'overrides.json', tmp_path / 'branch.json', tmp_path / 'old.json'
    current = {'Ada Example': {'home_department': 'Computer Science', 'why_home_department': 'Newer verified home'}}
    target.write_text(json.dumps(current))
    branch.write_bytes(target.read_bytes())
    baseline = root / 'baseline/usc'
    baseline.mkdir(parents=True)
    (baseline / 'pis.json').write_text(json.dumps([dict(pi='Ada Example', names=['Ada Example'])]))
    raw = b'Ada Example joined USC in August 2018 as a professor.'
    digest = hashlib.sha256(raw).hexdigest()
    source = tmp_path / 'source.json.gz'
    with gzip.open(source, 'wt') as stream:
        json.dump(dict(sha256=digest, raw_base64=base64.b64encode(raw).decode(), layout_text=raw.decode()), stream)
    period = dict(start='2018-08', end=None, asof='2026-12-03', reviewed='prior-source-worker', evidence=[
        dict(url='https://example.edu/ada', sha256=digest, original_file=source.name, quote=raw.decode())])
    old.write_text(json.dumps({'Ada Example': {'periods': [period]}}))
    monkeypatch.setattr(module.P, 'SCRATCH', tmp_path)
    monkeypatch.setattr(module.P, 'CODE', private)
    monkeypatch.setattr(module.P, 'data', lambda *args, **kwargs: target)
    monkeypatch.setattr(module.P, 'reviewed_path', lambda *args, **kwargs: branch)
    return module, old, target, branch, period, tmp_path


def test_prior_period_is_restored_without_replacing_newer_home_decisions(case):
    module, old, target, branch, period, root = case
    module.recover(old, root, root, apply=True)
    restored = json.loads(target.read_text())['Ada Example']
    assert restored['periods'] == [period]
    assert restored['home_department'] == 'Computer Science'
    assert restored['why_home_department'] == 'Newer verified home'
    assert branch.read_bytes() == target.read_bytes()


def test_contradicted_prior_quote_cannot_mutate_any_inputs(case):
    module, old, target, branch, period, root = case
    period['evidence'][0]['quote'] = 'Ada Example joined USC in August 2016.'
    old.write_text(json.dumps({'Ada Example': {'periods': [period]}}))
    before = target.read_bytes(), branch.read_bytes()
    with pytest.raises(AssertionError, match='inspect the conflicts'):
        module.recover(old, root, root, apply=True)
    assert (target.read_bytes(), branch.read_bytes()) == before


def test_a_conflicting_current_period_is_preserved_for_review(case):
    module, old, target, branch, period, root = case
    target.write_text(json.dumps({'Ada Example': {'periods': [dict(period, start='2020-08')]}}))
    branch.write_bytes(target.read_bytes())
    before = target.read_bytes(), branch.read_bytes()
    with pytest.raises(AssertionError, match='inspect the conflicts'):
        module.recover(old, root, root, apply=True)
    assert (target.read_bytes(), branch.read_bytes()) == before


def load_coherence():
    repository = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location('_native_coherence_test', repository / 'reports/papers/madison-usc-nanjing-20261209/verify_native.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.coherence


def test_partial_promotion_of_empty_lab_counter_cannot_hide_retained_papers():
    coherence = load_coherence()
    pis = [dict(pi='Ada Example', counts=dict(labPapers=0))]
    report = dict(counts=dict(pis=1,lab_papers=0,pis_with_lab_papers=0))
    with pytest.raises(AssertionError,match='lab/paper counter mismatch'):
        coherence(pis,[dict(pi='Ada Example')],report)


def test_stale_report_nonempty_lab_count_cannot_pass_with_matching_paper_total():
    coherence = load_coherence()
    pis = [dict(pi='Ada Example',counts=dict(labPapers=1))]
    report = dict(counts=dict(pis=1,lab_papers=1,pis_with_lab_papers=0))
    with pytest.raises(AssertionError,match='report counter mismatch'):
        coherence(pis,[dict(pi='Ada Example')],report)


def load_year_restore():
    repository=Path(__file__).resolve().parents[1]
    spec=importlib.util.spec_from_file_location('_year_proof_test',repository/'reports/papers/madison-usc-nanjing-20261209/restore_usc_year_proofs.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_prior_calendar_observation_never_becomes_an_inferred_interval(case):
    _,old,target,branch,period,root=case
    proof=dict(period['evidence'][0],observed='2018-08',rank='ladder',reviewed_by='prior-source-worker')
    old.write_text(json.dumps({'Ada Example':{'year_proofs':[proof]}}))
    load_year_restore().main(old,root,root,apply=True)
    row=json.loads(target.read_text())['Ada Example']
    assert row['year_proofs']==[proof]
    assert 'periods'not in row
    assert row['home_department']=='Computer Science'
    assert branch.read_bytes()==target.read_bytes()


def test_a_year_observation_with_a_contradicted_source_cannot_be_restored(case):
    _,old,target,branch,period,root=case
    proof=dict(period['evidence'][0],observed='2018-08',rank='ladder',reviewed_by='prior-source-worker',quote='Ada Example joined another school.')
    old.write_text(json.dumps({'Ada Example':{'year_proofs':[proof]}}))
    before=target.read_bytes(),branch.read_bytes()
    with pytest.raises(AssertionError):
        load_year_restore().main(old,root,root,apply=True)
    assert(target.read_bytes(),branch.read_bytes())==before

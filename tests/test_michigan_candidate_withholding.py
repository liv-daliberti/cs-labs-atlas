"""Supplementary withholding cannot become an unreviewed identity grant."""
import copy
import hashlib
import json
from pathlib import Path
import runpy

import pytest


SEAL = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                         'reports/schools/michigan-stage5-close-20261209/seal_private_plan.py'))


def write(path, value):
    path.write_text(json.dumps(value))


def ref(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


@pytest.fixture
def packet(tmp_path):
    diagnostic, store = tmp_path / 'diagnostic.json', tmp_path / 'baseline.sqlite'
    diagnostic.write_text('{}')
    store.write_bytes(b'fixed baseline fixture')
    old = dict(dblp=['https://dblp.org/pid/prior/1'], orcid=['0000-prior'],
               openalex=['https://openalex.org/APRIOR'])
    new = dict(old, dblp_drop=['https://dblp.org/pid/candidate/2'],
               why_dblp_drop='Unreviewed automatic candidate; retain prior reviewed anchors.')
    source = dict(schema_version=1, school='michigan', source_workers=['worker'],
                  native_scope_diagnostic=ref(diagnostic), baseline_store=ref(store),
                  cases=[dict(person='Existing PI', before_record=old, record=new,
                              candidate_pid='https://dblp.org/pid/candidate/2',
                              prior_native_identity=dict(dblp=old['dblp']))])
    proposal, review = tmp_path / 'proposal.json', tmp_path / 'review.json'
    write(proposal, source)
    signed = dict(verdict='pass', reviewer='independent', accepted_proposal=ref(proposal),
                  cases={'Existing PI': dict(verdict='pass')})
    write(review, signed)
    baseline = {'identity-bindings-school.json': {'Existing PI': copy.deepcopy(old)}}
    return source, signed, proposal, review, baseline


def check(packet, update_signature=True):
    source, signed, proposal, review, baseline = packet
    write(proposal, source)
    if update_signature:
        signed['accepted_proposal'] = ref(proposal)
    write(review, signed)
    return SEAL['candidate_holds'](proposal, review, baseline, ['worker'])


def test_exact_withholding_retains_existing_positive_grants(packet):
    cases, refs = check(packet)
    assert cases[0]['record']['orcid'] == ['0000-prior']
    assert cases[0]['record']['dblp'] == ['https://dblp.org/pid/prior/1']
    assert len(refs) == 2


def test_exact_list_form_independent_receipt_is_supported(packet):
    packet[1]['cases'] = [dict(person='Existing PI', verdict='pass')]
    cases, _ = check(packet)
    assert len(cases) == 1


@pytest.mark.parametrize('field,value', [('aliases', ['Another Person']),
                                        ('orcid', []),
                                        ('openalex', ['https://openalex.org/ANEW']),
                                        ('no_papers', True)])
def test_reviewed_withholding_still_cannot_mutate_other_science(packet, field, value):
    packet[0]['cases'][0]['record'][field] = value
    with pytest.raises(ValueError, match='another scientific field'):
        check(packet)


def test_prior_identifier_cannot_be_revoked_even_with_matching_signature(packet):
    case = packet[0]['cases'][0]
    case['candidate_pid'] = case['prior_native_identity']['dblp'][0]
    case['record']['dblp_drop'] = [case['candidate_pid']]
    with pytest.raises(ValueError, match='prior native DBLP grant'):
        check(packet)


def test_missing_case_verdict_is_not_a_complete_review(packet):
    packet[1]['cases'] = {}
    with pytest.raises(ValueError, match='every exact decision'):
        check(packet)


def test_source_worker_cannot_sign_withholding(packet):
    packet[1]['reviewer'] = 'worker'
    with pytest.raises(ValueError, match='reviewer authored'):
        check(packet)


def test_changed_source_cannot_reuse_an_old_review(packet):
    packet[0]['cases'][0]['record']['why_dblp_drop'] += ' Changed later.'
    with pytest.raises(ValueError, match='another proposal'):
        check(packet, update_signature=False)

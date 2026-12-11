"""A source-role correction cannot silently change identities or exclude valid PIs."""
import copy
import json
from pathlib import Path
import runpy

import pytest


ROLE = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                         'reports/schools/michigan-stage5-close-20261209/role_repairs.py'))


@pytest.fixture
def packet(tmp_path):
    original = tmp_path / 'source.html'
    original.write_text('<h1>Example Professor</h1><p>Professor Emeritus</p>')
    native = tmp_path / 'pis.json'
    person = dict(pi='Example Professor')
    native.write_text(json.dumps([person]))
    intake = tmp_path / 'intake.json'
    intake.write_text(json.dumps(dict(people=1, baseline_native_pi_file=ROLE['reference'](native),
        cases=[dict(person='Example Professor', baseline_native_pi=person)])))
    matrix = tmp_path / 'class.json'
    matrix.write_text(json.dumps(dict(school='michigan', baseline_intake=ROLE['reference'](intake),
        summary=dict(people=1, scalar_source_assertion_cases=1), cases=[dict(person='Example Professor',
            baseline_native_pi=person, affected_assertion_type='omitted_emeritus_qualifier')])) )
    old = dict(name='Example Professor', is_pi=True, pi_basis=dict(kind='ladder_faculty'),
               dblp=['https://dblp.org/pid/prior/1'], rank='ladder')
    row = [12, 0, 4, None, None, copy.deepcopy(old)]
    proposal = dict(schema_version=1, school='michigan', source_workers=['worker'],
        complete_role_class_review=ROLE['reference'](matrix), baseline_native_pi=ROLE['reference'](native),
        cases=[dict(person='Example Professor', native_disposition='retain_pi_with_corrected_role_points',
            why='Withdraw a truncated source assertion; retain the historical source and identifiers.',
            source_evidence=[dict(**ROLE['reference'](original), url='https://example.edu/person', quote='Professor Emeritus')],
            operations=[dict(layer='census-additions.json', before_id=12, before_record=old,
                record=dict(old, title_as_listed='Historical Professor'))])])
    path, signed_path = tmp_path / 'proposal.json', tmp_path / 'review.json'
    review = dict(verdict='pass', reviewer='independent', cases={'Example Professor': dict(
        verdict='pass', native_disposition='retain_pi_with_corrected_role_points')})
    return proposal, review, path, signed_path, row


def check(packet, resign=True):
    proposal, review, path, signed_path, row = packet
    path.write_text(json.dumps(proposal))
    if resign:
        review['accepted_proposal'] = ROLE['reference'](path)
    signed_path.write_text(json.dumps(review))
    return ROLE['reviewed_repairs'](path, signed_path, '/baseline', ['worker'], lambda *a, **kw: [row])


def test_exact_source_role_withdrawal_keeps_prior_identifiers(packet):
    operations, refs, cases = check(packet)
    assert operations[0]['record']['dblp'] == packet[4][5]['dblp']
    assert len(refs) == 2 and cases[0]['person'] == 'Example Professor'


@pytest.mark.parametrize('field,value', [('dblp', []), ('orcid', ['new-orcid']),
    ('aliases', ['Another Person']), ('lab_units', ['another-lab']), ('collection_person_id', 'new-person')])
def test_signed_role_correction_cannot_change_identity_or_group_scope(packet, field, value):
    packet[0]['cases'][0]['operations'][0]['record'][field] = value
    with pytest.raises(ValueError, match='another scientific field'):
        check(packet)


def test_retained_historical_pi_cannot_be_withheld(packet):
    packet[0]['cases'][0]['operations'][0]['record'].update(is_pi=False, pi_basis=None)
    with pytest.raises(ValueError, match='retained valid PI'):
        check(packet)


def test_corrected_source_observation_keeps_a_valid_historical_pi(packet):
    case = packet[0]['cases'][0]
    case['native_disposition'] = 'retain_pi_with_corrected_role_points'
    case['operations'][0]['record'] = dict(case['operations'][0]['before_record'], title_as_listed='Historical Professor')
    packet[1]['cases']['Example Professor']['native_disposition'] = case['native_disposition']
    operations, _, _ = check(packet)
    assert operations[0]['record']['is_pi'] is True


def test_source_worker_cannot_sign_the_role_correction(packet):
    packet[1]['reviewer'] = 'worker'
    with pytest.raises(ValueError, match='reviewer authored'):
        check(packet)


def test_every_disposition_requires_an_exact_independent_verdict(packet):
    packet[1]['cases']['Example Professor'].pop('native_disposition')
    with pytest.raises(ValueError, match='exact native disposition'):
        check(packet)


def test_baseline_store_record_must_still_match(packet):
    packet[4][5]['rank'] = 'another-rank'
    with pytest.raises(ValueError, match='store preimage changed'):
        check(packet)


def test_role_source_original_is_rehashed(packet):
    Path(packet[0]['cases'][0]['source_evidence'][0]['path']).write_text('Changed bytes')
    with pytest.raises(ValueError, match='original changed'):
        check(packet)


def test_changed_source_proposal_cannot_reuse_a_signature(packet):
    check(packet)
    packet[0]['cases'][0]['why'] += ' Changed later.'
    with pytest.raises(ValueError, match='exact proposal'):
        check(packet, resign=False)


def test_shared_source_override_cannot_preserve_a_publication_mask(packet):
    case = packet[0]['cases'][0]
    old = dict(no_papers=True, why_no_papers='Old blanket reason')
    op = dict(layer='census-overrides.json', shared=True, before_id=12, entry_key='michigan',
              sub_key='Example Professor', before_record=old,
              record=dict(old, exclude=True, why='Unsupported role'))
    case['operations'] = [op]
    case['native_disposition'] = 'withhold_unproven_pi_basis'
    packet[1]['cases']['Example Professor']['native_disposition'] = case['native_disposition']
    packet[4][:] = [12, 0, 4, 'michigan', 'Example Professor', copy.deepcopy(old)]
    with pytest.raises(ValueError, match='publication mask'):
        check(packet)


def test_shared_source_scope_is_explicit_and_identity_holds_are_removed(packet):
    case = packet[0]['cases'][0]
    old = dict(no_papers=True, why_no_papers='Old blanket reason')
    case['operations'] = [dict(layer='census-overrides.json', shared=True, before_id=12,
        entry_key='michigan', sub_key='Example Professor', before_record=old,
        record=dict(exclude=True, why='Unsupported PI basis; no absence claim.'))]
    case['native_disposition'] = 'withhold_unproven_pi_basis'
    packet[1]['cases']['Example Professor']['native_disposition'] = case['native_disposition']
    packet[4][:] = [12, 0, 4, 'michigan', 'Example Professor', copy.deepcopy(old)]
    operations, _, _ = check(packet)
    assert operations[0]['shared'] and not operations[0]['record'].get('no_papers')


def test_a_new_school_local_role_correction_cannot_introduce_a_new_pi(packet):
    proposal, review, path, signed_path, _ = packet
    case = proposal['cases'][0]
    case['operations'] = [dict(layer='census-overrides-school.json', entry_key='Example Professor',
        before_id=None, before_record=None, record=dict(why='Exact source-role correction'))]
    path.write_text(json.dumps(proposal))
    review['accepted_proposal'] = ROLE['reference'](path)
    signed_path.write_text(json.dumps(review))
    operations, _, _ = ROLE['reviewed_repairs'](path, signed_path, '/baseline', ['worker'], lambda *a, **kw: [])
    assert operations[0]['entry_key'] == 'Example Professor'
    case['operations'][0]['layer'] = 'census-additions.json'
    path.write_text(json.dumps(proposal))
    review['accepted_proposal'] = ROLE['reference'](path)
    signed_path.write_text(json.dumps(review))
    with pytest.raises(ValueError, match='school-local correction map'):
        ROLE['reviewed_repairs'](path, signed_path, '/baseline', ['worker'], lambda *a, **kw: [])


def test_empty_matrix_cannot_stand_in_for_complete_source_class(packet):
    matrix = Path(packet[0]['complete_role_class_review']['path'])
    matrix.write_text('{}')
    packet[0]['complete_role_class_review'] = ROLE['reference'](matrix)
    with pytest.raises(ValueError, match='matrix schema'):
        check(packet)


def test_truncated_matrix_cannot_omit_an_affected_person(packet):
    matrix = Path(packet[0]['complete_role_class_review']['path'])
    content = json.loads(matrix.read_text())
    content['cases'] = []
    matrix.write_text(json.dumps(content))
    packet[0]['complete_role_class_review'] = ROLE['reference'](matrix)
    with pytest.raises(ValueError, match='every baseline person'):
        check(packet)


def test_matrix_cannot_change_old_native_facts(packet):
    matrix = Path(packet[0]['complete_role_class_review']['path'])
    content = json.loads(matrix.read_text())
    content['cases'][0]['baseline_native_pi']['orcid'] = ['invented']
    matrix.write_text(json.dumps(content))
    packet[0]['complete_role_class_review'] = ROLE['reference'](matrix)
    with pytest.raises(ValueError, match='baseline facts differ'):
        check(packet)


def test_withhold_disposition_cannot_be_a_noop(packet):
    packet[0]['cases'][0]['native_disposition'] = 'withhold_unproven_pi_basis'
    packet[1]['cases']['Example Professor']['native_disposition'] = 'withhold_unproven_pi_basis'
    with pytest.raises(ValueError, match='Withheld census admission'):
        check(packet)

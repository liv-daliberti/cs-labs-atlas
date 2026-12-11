"""Scientific role corrections do not waive losses of papers or relationships."""
import copy
from pathlib import Path
import runpy

import pytest


INSPECT = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    'reports/schools/michigan-stage5-close-20261209/identity_scopes.py'))['inspect']


@pytest.fixture
def population():
    scopes, people = {}, []
    for i in range(84):
        name, pid = f'Reviewed Faculty {i}', f'https://dblp.org/pid/reviewed/{i}'
        policy = dict(decision='withhold_provider_metadata', allowed=[])
        scopes[name] = dict(global_dblp=[pid], explicit_orcid=[], global_openalex=[],
                            provider_orcid_policy=policy, finite_owned_works=[])
        people.append(dict(pi=name, dblp=[pid], dblpPids=[f'reviewed/{i}'], dblpOrcidReview=policy))
    people.append(dict(pi='Unsupported Appointment', counts=dict(labPapers=0, students=0, members=0, studentPaperLinks=0)))
    board = dict(allowed_identity_scopes=scopes, allowed_changed_people=list(scopes),
                 source_cases=[dict(person=n, allowed_identity_scope=s) for n, s in scopes.items()],
                 supplemental_role_repairs=dict(proposal=dict(path='exact-proposal', sha256='a' * 64),
                     independent_review=dict(path='independent-review', sha256='b' * 64),
                     cases=[dict(person='Unsupported Appointment', native_disposition='withhold_unproven_pi_basis')]))
    return board, people, copy.deepcopy(people[:-1])


def test_exact_reviewed_unsupported_empty_pi_can_be_withheld(population):
    board, before, after = population
    result = INSPECT(board, before, after)
    assert result['passed']
    assert result['observations']['Unsupported Appointment']['source_role_withholding']


@pytest.mark.parametrize('field', ['labPapers', 'students', 'members', 'studentPaperLinks'])
def test_role_correction_cannot_waive_an_existing_relationship_or_paper(population, field):
    board, before, after = population
    before[-1]['counts'][field] = 1
    assert not INSPECT(board, before, after)['passed']


def test_unreviewed_pi_removal_still_fails(population):
    board, before, after = population
    board.pop('supplemental_role_repairs')
    assert not INSPECT(board, before, after)['passed']


def test_withholding_must_actually_be_reflected_by_the_candidate(population):
    board, before, after = population
    after.append(copy.deepcopy(before[-1]))
    assert not INSPECT(board, before, after)['passed']


def test_new_person_admission_cannot_hide_behind_a_role_correction(population):
    board, before, after = population
    after.append(dict(pi='Unreviewed New Person'))
    assert not INSPECT(board, before, after)['passed']


def test_an_original_identity_repair_case_cannot_be_withheld(population):
    board, before, after = population
    board['supplemental_role_repairs']['cases'][0]['person'] = before[0]['pi']
    with pytest.raises(AssertionError, match='silently become'):
        INSPECT(board, before, after)

"""Calendar-source repairs outside the identity batch cannot escape claim replay."""
from pathlib import Path
import runpy
from types import SimpleNamespace

import pytest


CHECKER = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    'reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py'))
POPULATION = CHECKER['complete_claim_population']


def test_new_claim_outside_identity_batch_is_also_checked():
    people = tuple(f'Identity Faculty {i}' for i in range(84))
    old = [dict(pi='Historical Faculty', work='existing', year=2020)]
    new = old + [dict(pi='Historical Faculty', work='new', year=2016)]
    result = POPULATION(people, old, new, {*people, 'Historical Faculty'})
    assert result == people + ('Historical Faculty',)


def test_changed_date_on_a_prior_work_is_an_actual_new_claim():
    people = tuple(f'Identity Faculty {i}' for i in range(84))
    old = [dict(pi='Other Faculty', work='same', date='2024-01-01')]
    new = [dict(pi='Other Faculty', work='same', date='2025-01-01')]
    assert POPULATION(people, old, new, {*people, 'Other Faculty'})[-1] == 'Other Faculty'


def test_unchanged_outside_claim_does_not_create_a_duplicate_repair_scope():
    people = tuple(f'Identity Faculty {i}' for i in range(84))
    claim = dict(pi='Other Faculty', work='same')
    assert POPULATION(people, [claim], [claim], {*people, 'Other Faculty'}) == people


def test_orphan_new_claim_fails_before_source_replay():
    people = tuple(f'Identity Faculty {i}' for i in range(84))
    with pytest.raises(ValueError, match='no native PI'):
        POPULATION(people, [], [dict(pi='Missing PI', work='new')], people)


@pytest.mark.parametrize('identity,source', [('pi_orcid', 'dblp_recover:page1_arxiv'),
                                           ('dblp_person_page', 'openalex')])
def test_recovered_route_cannot_accept_a_different_identity_route(tmp_path, identity, source):
    # A DBLP-looking identifier alone cannot turn an unsupported OpenAlex claim
    # into an accepted recovered publication.
    papers = SimpleNamespace(recovered_source=lambda *_: pytest.fail('ineligible route read a recovery'))
    row = dict(pi='PI', oa='https://dblp.org/rec/conf/x/Paper23', identity=identity,
               source=source, authorship={'page1': {'dblp_key': 'conf/x/Paper23'}})
    result = CHECKER['recovered_dblp_route'](
        row, {'pi': 'PI'}, SimpleNamespace(), None, papers,
        {'pass': True, 'checked': True, 'failures': []}, tmp_path / 'absent.sqlite')
    assert result['failures']
    assert not result['raw_authorship_checked']
    assert result['supported_identity_groups'] == 0


def test_recovered_route_requires_its_exact_owned_publication(tmp_path):
    papers = SimpleNamespace(recovered_source=lambda *_: [])
    row = dict(pi='PI', oa='https://dblp.org/rec/conf/x/Paper23', identity='dblp_person_page',
               source='dblp_recover:page1_arxiv', authorship={'page1': {'dblp_key': 'conf/x/Paper23'}})
    result = CHECKER['recovered_dblp_route'](
        row, {'pi': 'PI'}, SimpleNamespace(), None, papers,
        {'pass': True, 'checked': True, 'failures': []}, tmp_path / 'absent.sqlite')
    assert 'one exact retained' in result['failures'][0]
    assert not result['individual_school_affiliated']

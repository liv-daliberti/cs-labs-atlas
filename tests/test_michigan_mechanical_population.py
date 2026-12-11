"""Calendar-source repairs outside the identity batch cannot escape claim replay."""
from pathlib import Path
import runpy

import pytest


POPULATION = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    'reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py'))['complete_claim_population']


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

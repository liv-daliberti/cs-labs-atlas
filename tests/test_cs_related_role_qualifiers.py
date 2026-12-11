"""Own appointment qualifiers survive extraction and cannot supply a false ladder role."""
import pytest

import cs_related_school as C


def evidence(text, observed='20261029'):
    return C.faculty_evidence([('Robotics', 'source', 'sha', observed, text)], ['Ankit Goyal'])


@pytest.mark.parametrize('qualifier', ['Fall 2027', '2027', 'starting September 2027', 'effective 2027'])
def test_own_future_start_is_compared_to_source_observation(qualifier):
    assert evidence(f'Ankit Goyal Assistant Professor ({qualifier})') == []


def test_later_retrieval_cannot_make_a_historical_future_start_current():
    assert evidence('Ankit Goyal Assistant Professor (Fall 2027)', observed='2026-10-29') == []


def test_past_start_qualifier_is_preserved_without_inventing_an_interval():
    text = 'Ankit Goyal Assistant Professor (Fall 2025)'
    row, = evidence(text)
    assert row['quote'] == text and row['ladder']
    assert row['observed'] == '20261029'
    assert 'historical_appointment' not in row


def test_a_later_paper_or_next_person_does_not_change_this_role():
    row, = evidence('Ankit Goyal Assistant Professor Research publications: Conference 2027')
    assert row['ladder'] and row['quote'] == 'Ankit Goyal Assistant Professor'
    row, = evidence('Ankit Goyal Assistant Professor Contact Bob Jones Assistant Professor (Fall 2027)')
    assert row['ladder']


@pytest.mark.parametrize('role', ['Professor Emeritus',
    'Assistant Professor/PostDoctoral/Presidential Fellow',
    'Assistant Professor / Post Doctoral / Presidential Fellow'])
def test_non_ladder_qualifier_remains_in_literal_source_quote(role):
    text = 'Ankit Goyal ' + role
    row, = evidence(text)
    assert row['ladder'] is False
    assert row['quote'] == text


def test_unknown_observation_does_not_prove_a_dated_future_role():
    assert evidence('Ankit Goyal Assistant Professor (Fall 2027)', observed='') == []

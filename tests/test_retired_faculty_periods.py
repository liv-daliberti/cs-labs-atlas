"""Retiring an inferred interval must affect both the native reader and gate."""
import copy

import pytest

import source_role_corrections as SRC
import stage_gate as G


@pytest.fixture
def periods():
    source = dict(url='https://example.edu/profile', sha256='a' * 64, quote='Example Professor Emeritus',
                  supported_role_year=2017)
    return [dict(name='Example Faculty', facultyStart='2017', facultyEnd=None, evidence=[copy.deepcopy(source)],
        retired_by_source_review=dict(why='These observations prove individual years, not an open interval.',
            reviewed_by='worker', independently_reviewed_by='independent',
            disposition='replace_inferred_continuity_with_year_points', replacement_year_proofs=[source])),
        dict(name='Supported Faculty', facultyStart='2016', facultyEnd='2020')]


def test_retired_interval_is_not_a_native_period_and_history_is_preserved(periods):
    original = copy.deepcopy(periods)
    assert SRC.active_periods(periods) == [periods[1]]
    assert periods == original


def test_stage_four_cannot_count_a_retired_interval_as_a_settled_window(periods, monkeypatch):
    monkeypatch.setattr(G, 'read', lambda *a: periods)
    monkeypatch.setattr(G.CO, 'section', lambda *a: {})
    actual, _, have = G.periods_have('test')
    assert actual == [periods[1]]
    assert have == {'Supported Faculty'}


@pytest.mark.parametrize('field,value', [('independently_reviewed_by', 'worker'), ('why', ''),
    ('replacement_year_proofs', []), ('disposition', 'waive_continuity')])
def test_malformed_or_self_signed_retirement_fails_closed(periods, field, value):
    periods[0]['retired_by_source_review'][field] = value
    with pytest.raises(ValueError, match='independent review'):
        SRC.active_periods(periods)

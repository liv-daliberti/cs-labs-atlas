"""A stale later profile cannot bridge an explicitly documented death."""
import pytest

from pihier.periods import bridge_periods, contains, listings_after_move


@pytest.mark.parametrize('kind', ['faculty_end_deceased', 'faculty_end_moved'])
def test_end_only_departure_blocks_gap_without_granting_an_appointment(kind):
    periods = [dict(id='first', start='2018-06-01', end=None, asof='2018-06-01'),
               dict(id='later_stale_capture', start='2026-01-01', end=None, asof='2026-01-01'),
               dict(id='explicit_end', start=None, end='2025-12-16', evidence=[dict(kind=kind)])]
    direct = {year: 2 for year in range(2019, 2026)}
    assert bridge_periods(periods[:2], direct)
    assert bridge_periods(periods, direct) == []
    assert contains(None, '2025-12-16', '2024-06-01') == 'unresolved'


def test_end_only_death_preserves_earlier_listings_and_separates_later_capture():
    listings = {2021: dict(year=2021), 2025: dict(year=2025), 2026: dict(year=2026)}
    marker = dict(start=None, end='2025-12-16', evidence=[dict(kind='faculty_end_deceased')])
    assert listings_after_move(listings, [], [marker]) == {2026: listings[2026]}


def test_finite_title_term_is_not_a_departure():
    periods = [dict(id='first', start='2018-06-01', end=None, asof='2018-06-01'),
               dict(id='next', start='2022-01-01', end=None, asof='2022-01-01'),
               dict(id='title_term', start='2018', end='2020', evidence=[dict(kind='named_professorship_term')])]
    assert bridge_periods(periods, {2019: 1, 2020: 1, 2021: 1})

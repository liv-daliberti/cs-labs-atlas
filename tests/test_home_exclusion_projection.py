"""Reviewed faculty exclusions also govern the generated home inventory."""
import home_departments_released as H
from home_departments_school import seed_reviewed_native_homes


def test_stale_positive_census_flag_cannot_restore_excluded_home():
    source = dict(url='https://example.edu/faculty', sha256='a' * 64,
                  quote='Alex Professor of Computing')
    census = [dict(name='Excluded Alex', is_pi=True, departments=['CSD'], pi_basis=source),
              dict(name='Retained Alex', is_pi=True, departments=['CSD'], pi_basis=source)]
    original_flags = [row['is_pi'] for row in census]
    rows = H.build(census, set(), ['CSD'], {'Excluded Alex': {'exclude': True}})
    assert [row['name'] for row in rows] == ['Retained Alex']
    assert rows[0]['status'] == 'accepted' and rows[0]['home_department'] == 'CSD'
    assert [row['is_pi'] for row in census] == original_flags


def test_old_native_pi_cannot_reseed_a_reviewed_exclusion():
    rows = []
    native = [dict(pi='Excluded Alex'), dict(pi='Retained Alex')]
    decisions = {'Excluded Alex': dict(exclude=True, home_department='CSD'),
                 'Retained Alex': dict(home_department='CSD')}
    seed_reviewed_native_homes(rows, native, decisions, 'fixture')
    assert [row['name'] for row in rows] == ['Retained Alex']

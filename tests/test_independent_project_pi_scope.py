import collections
import copy
from types import SimpleNamespace

import pytest

from pihier.papers import enforce_independent_pi_scope
from pihier.periods import independent_pi_date_supported


def research_pi(start='2017-01'):
    return dict(pi='Research PI', periods=[dict(start='2015', end='2017')], piBasis=dict(
        kind='independent_project_pi', source_asserted_grant_period=dict(
            start=start, end='2019-12', datePrecision='month'), appointment_overlap_supported_years=[2017]))


@pytest.mark.parametrize(('date', 'supported'), [('2016', False), ('2016-12-31', False),
                                              ('2017', True), ('2017-05-09', True),
                                              ('2018', False), ('2026', False)])
def test_project_pi_scope_does_not_extend_faculty_or_independence_dates(date, supported):
    person = research_pi()
    before = copy.deepcopy(person)
    assert independent_pi_date_supported(person, date) is supported
    assert person == before


def test_year_only_paper_cannot_invent_eligibility_before_a_midyear_grant():
    person = research_pi('2017-06')
    assert not independent_pi_date_supported(person, '2017')
    assert not independent_pi_date_supported(person, '2017-05-31')
    assert independent_pi_date_supported(person, '2017-07-01')


def test_all_paper_routes_are_filtered_before_links_without_changing_other_pi_scope():
    def row(pi, year):
        return dict(pi=pi, year=year, date=str(year), work=None, appointment=dict(listing=year), identity='reviewed')
    ctx = SimpleNamespace(pid0={'Research PI': research_pi(), 'Other PI': dict(pi='Other PI')},
        rows=[row('Research PI', 2016), row('Research PI', 2017), row('Other PI', 2016)],
        n=collections.Counter({'lab_papers': 3, 'identity:reviewed': 3}))
    enforce_independent_pi_scope(ctx)
    assert [(r['pi'], r['year']) for r in ctx.rows] == [('Research PI', 2017), ('Other PI', 2016)]
    assert ctx.n['lab_papers'] == ctx.n['identity:reviewed'] == 2
    assert ctx.n['outside_independent_pi_scope'] == 1
    assert ctx.pid0['Research PI']['periods'] == [dict(start='2015', end='2017')]


def test_missing_project_eligibility_scope_fails_closed():
    with pytest.raises(ValueError, match='eligibility scope'):
        independent_pi_date_supported(dict(piBasis=dict(kind='independent_project_pi')), '2017')

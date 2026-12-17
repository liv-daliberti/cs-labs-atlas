"""D-0191 (owner 2026-12-17): a stage-4 gap year whose source ladder is exhausted after 2+ logged rounds closes as SEARCHED_NO_SOURCE:
gate 4 counts it closed, and the build never bridges a paper into it (R-PAP-28/37 skip it)."""
import census_overrides as CO
import stage_gate as SG
from pihier.periods import bridge_periods


def _o(years, rounds=2, ladder=None, **kw):
    ladder = {str(y): 'dept list CDX empty; catalog 404' for y in years} if ladder is None else ladder
    return dict(unproven_years=list(years), why_unproven='searched', gap_ladder=ladder,
                searched_no_source=dict(years=list(years), rounds=rounds, decision='D-0191'), **kw)


def test_helper_needs_two_rounds_and_a_ladder_log_per_year():
    assert CO.searched_no_source_years(_o([2018, 2020])) == {2018, 2020}
    assert CO.searched_no_source_years(_o([2018], rounds=1)) == set()
    assert CO.searched_no_source_years(_o([2018, 2020], ladder={'2018': 'x'})) == {2018}   # 2020 has no log
    assert CO.searched_no_source_years(_o([2018], ladder=[{'year': 2018, 'tried': 'x'}])) == {2018}
    assert CO.searched_no_source_years({}) == set() and CO.searched_no_source_years(None) == set()


def _gate(monkeypatch, gaps):
    monkeypatch.setattr(SG, 'span_gaps', lambda x: list(gaps))
    monkeypatch.setattr(SG, 'proven_years', lambda key, name, o=None: set())
    monkeypatch.setattr(SG, 'interpolated_only_years', lambda key, x, o: [])


def test_gate_closes_only_when_every_gap_year_is_searched_no_source(monkeypatch):
    _gate(monkeypatch, [2018, 2019])
    x = dict(name='Ann', years_listed=[2017, 2020])
    assert SG.period_basis('k', x, set(), {'Ann': _o([2018, 2019])}) == 'searched_no_source'
    assert SG.period_basis('k', x, set(), {'Ann': _o([2018], ladder={'2018': 'x'}) | dict(unproven_years=[2018, 2019])}) == 'gap_unresolved'
    assert SG.period_basis('k', x, set(), {'Ann': _o([2018, 2019], rounds=1)}) == 'gap_unresolved'   # one round is not exhausted


def test_the_build_never_bridges_into_a_searched_no_source_year():
    a = dict(id='a', start='2016', end=None, asof='2017-05-01', evidence=[{}])
    b = dict(id='b', start='2020', end=None, evidence=[{}])
    direct = {2018: 3, 2019: 4}
    assert bridge_periods([a, b], direct)   # every year between has school-credited works: bridged
    sns = {2019}
    assert bridge_periods([a, b], {y: c for y, c in direct.items() if y not in sns}) == []   # what continuity_bridges passes

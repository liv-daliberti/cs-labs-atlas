"""The second look at open PIs (Georgia Tech 2026-11-04)."""
import periods_school as PS


def test_home_hosts_match_unit_names_either_way(monkeypatch):
    monkeypatch.setattr(PS.S, 'get', lambda key: {'departments': [{'name': 'School of Interactive Computing', 'url': 'https://ic.gatech.edu/'}],
                                                   'affiliated_units': [{'name': 'George W. Woodruff School of Mechanical Engineering', 'url': 'https://me.gatech.edu/faculty', 'listings': ['me.gatech.edu/faculty']}]})
    assert PS.home_hosts('k', 'Interactive Computing') == ['ic.gatech.edu']
    assert PS.home_hosts('k', 'George W. Woodruff School of Mechanical Engineering') == ['me.gatech.edu']
    assert PS.home_hosts('k', 'Nowhere') == []


def test_open_pis_are_the_gates_no_period_items(monkeypatch):
    import stage_gate as SG
    monkeypatch.setattr(SG, 'g4', lambda key: (['Ann Lee: no period, listing years [2016, 2018]', 'Bo: PI basis x'], {}))
    assert PS.open_pis('k') == ['Ann Lee']


def test_a_year_proven_by_the_deep_look_is_not_a_gap_for_the_gate(monkeypatch):
    import stage_gate as SG
    monkeypatch.setattr(SG, 'read', lambda p, default=None: {'Ann': {'evidence': {'2018': {}, '2019': {}}}})
    assert SG.proven_years('k', 'Ann') == {2018, 2019} and SG.proven_years('k', 'Bo') == set()


def test_partial_dated_evidence_proves_its_own_years_while_other_gaps_stay_open(monkeypatch):
    """D-0149: a dated source proves its year even when the PI's other gap years stay open (gap-year-evidence.json from the gaps
    step, and a reviewed census-overrides `gap_year_evidence` item); a year without a source keeps the PI UNRESOLVED."""
    import stage_gate as SG
    cap = dict(sha256='cd' * 32, quote='Ann Professor', kind='unit_page_capture')
    files = {'deep-gap-evidence.json': {}, 'gap-year-evidence.json': {'Ann': {'evidence': {
        '2017': cap, '2019': cap, '2020': dict(kind='interpolated_department_gap', quote='listed before and after')}, 'closed': False}}}
    monkeypatch.setattr(SG, 'read', lambda p, default=None: files.get(p.name, default))
    monkeypatch.setattr(SG.P, 'data', lambda name, key=None: __import__('pathlib').Path('/x') / name)
    monkeypatch.setattr(SG.CO, 'section', lambda key: {})
    item = dict(url='https://web.archive.org/web/2021/x', sha256='ab' * 32, quote='Ann Professor', observed='2021-03-01', proves_years=[2021])
    o = dict(unproven_years=[2017, 2018, 2019, 2021], why_unproven='searched', gap_year_evidence=[item, dict(url='u', proves_years=[2018])])
    assert SG.proven_years('k', 'Ann', o) == {2017, 2019, 2021}   # neither the interpolated 2020 nor the item without sha256/quote proves anything
    x = dict(name='Ann', years_listed=[2016, 2020, 2022])
    monkeypatch.setattr(SG, 'span_gaps', lambda x: [2017, 2018, 2019, 2021])
    monkeypatch.setattr(SG, '_statement_years', lambda key: {})
    assert SG.period_basis('k', x, set(), {'Ann': o}) == 'gap_unresolved'   # 2018 still open
    o2 = dict(o, gap_year_evidence=[item, dict(item, proves_years=[2018])])
    assert SG.period_basis('k', x, set(), {'Ann': o2}) == 'contiguous_listings'   # every gap year has its own dated source

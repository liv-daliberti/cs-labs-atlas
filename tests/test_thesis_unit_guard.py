import json

import fulltext_advisers_build as F


def test_guard_holds_department_outside_pi_units(tmp_path, monkeypatch):
    homes = tmp_path / 'homes.json'
    homes.write_text(json.dumps([{'name': 'Ping Wang', 'home_department': 'Computer Science', 'also': ['The Institute for Systems Research']}]))
    monkeypatch.setattr(F.P, 'data', lambda name, school=None: homes)
    import school_config as SC
    tmap = {'*': 'applied mathematics and scientific computation', 'Computer Science': 'computer science|electrical',
            'Institute for Systems Research': 'systems engineering'}
    monkeypatch.setattr(SC, 'get', lambda key: {'students': {'thesis_departments': tmap}})
    ok = F.thesis_unit_guard('x')
    assert ok('Ping Wang', 'Computer Science')[0]
    assert ok('Ping Wang', 'Systems Engineering')[0]          # 'The Institute for Systems Research' resolves to the charter key
    assert ok('Ping Wang', 'Applied Mathematics and Scientific Computation')[0]
    assert not ok('Ping Wang', 'Chemistry')[0]                # a namesake in another field is held
    assert not ok('Ping Wang', None)[0]
    assert not ok('Nobody', 'Computer Science')[0]


def test_no_guard_without_charter_table(monkeypatch):
    import school_config as SC
    monkeypatch.setattr(SC, 'get', lambda key: {})
    assert F.thesis_unit_guard('cornell') is None

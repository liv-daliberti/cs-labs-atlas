"""Isolated home corrections retain their evidence and cannot alter identity."""
import json

import pytest

import census_overrides as CO
import home_departments_school as H


def test_isolated_home_layer_can_supersede_a_false_directory_unit(tmp_path):
    evidence = dict(url='https://example.edu/person', sha256='a' * 64,
                    quote='Person Example Professor, Department of Learning')
    decision = dict(home_department='Learning', home_department_evidence=[evidence],
                    superseded_home_department='Media',
                    why_superseded_home_department='The school-wide directory was mislabeled as Media.')
    (tmp_path / 'home-department-decisions-school.json').write_text(json.dumps({'Person Example': decision}))
    resolve = lambda name, school=None: tmp_path / name
    section = CO.section('example', resolve=resolve)
    row = dict(name='Person Example', home_department='Media', also=[], evidence={})
    actual, = H.apply_reviewed_homes([row], section, lambda unit: unit)
    assert actual['home_department'] == 'Learning' and actual['also'] == []
    assert actual['superseded_home_department']['home_department'] == 'Media'
    assert actual['reviewed_home_evidence'] == [evidence]


def test_isolated_home_layer_still_refuses_identity_changes(tmp_path):
    (tmp_path / 'home-department-decisions-school.json').write_text(json.dumps({'Person Example': {'openalex': 'A123'}}))
    with pytest.raises(ValueError, match='only home fields'):
        CO.section('example', resolve=lambda name, school=None: tmp_path / name)

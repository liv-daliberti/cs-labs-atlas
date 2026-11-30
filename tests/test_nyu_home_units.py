"""NYU's dated Tandon CSE rows must not become Courant CS homes."""
import copy
import json
from pathlib import Path
import re
import tomllib

import atlas_paths as P
import census_overrides as CO
import home_departments_school as H
import stage_gate


def test_native_homes_keep_nyu_departments_distinct(tmp_path, monkeypatch):
    cfg = tomllib.loads((Path(__file__).resolve().parents[1] / 'schools/nyu.toml').read_text())
    specs = [('Courant Example', 'CS', 'Professor of Computer Science', 'Computer Science (Courant)'),
             ('Tandon Example', 'CSE', 'Associate Professor', 'Computer Science and Engineering (Tandon)')]
    faculty = [dict(name=name, is_pi=True, aliases=[], pi_basis=dict(kind='ladder_faculty'))
               for name, _, _, _ in specs]
    rows = [dict(name=name, dept=dept, titles=[title], observed='20200101',
                 capture_url='https://example.edu/' + dept, sha256='a' * 64,
                 quote=name + ' ' + title)
            for name, dept, title, _ in specs]
    for name, data in [('census-faculty.json', dict(faculty=faculty)), ('rows.json', rows)]:
        (tmp_path / name).write_text(json.dumps(data))
    monkeypatch.setattr(H.S, 'get', lambda key: copy.deepcopy(cfg))
    monkeypatch.setattr(P, 'data', lambda name, school=None: tmp_path / name)
    monkeypatch.setattr(P, 'data_w', lambda name, school=None: tmp_path / name)
    monkeypatch.setattr(CO, 'section', lambda key: {})
    monkeypatch.setattr(stage_gate, 'pis_of', lambda key: faculty)
    H.main('nyu')
    actual = {r['name']: r for r in json.loads((tmp_path / 'home-departments-school.json').read_text())}
    for name, _, _, expected in specs:
        assert actual[name]['status'] == 'accepted'
        assert actual[name]['home_department'] == expected
        assert actual[name]['evidence']['quote'].startswith(name)


def test_parent_courant_institute_does_not_prove_a_mathematics_department():
    cfg = tomllib.loads((Path(__file__).resolve().parents[1] / 'schools/nyu.toml').read_text())
    rx = re.compile(cfg['census']['home_units']['Mathematics'], re.I)
    assert rx.search('Mathematics') and rx.search('Courant Mathematics')
    assert not rx.search('Courant Institute of Mathematical Sciences')

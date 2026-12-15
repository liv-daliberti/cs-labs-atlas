"""An admitted source point cannot promote a name-matched native roster person."""
import gzip
import json

import pytest

import census_build as C


@pytest.mark.parametrize('prior_decision', [None, 'accepted', 'excluded_unresolved'])
@pytest.mark.parametrize('point_first', [False, True])
def test_source_only_point_preserves_roster_eligibility(tmp_path, monkeypatch, prior_decision, point_first):
    def path(name, school=None):
        return tmp_path / (school or 'shared') / name

    def writable(name, school=None):
        p = path(name, school)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    monkeypatch.setattr(C.P, 'data', path)
    monkeypatch.setattr(C.P, 'data_w', writable)
    monkeypatch.setattr(C.S, 'get', lambda key: dict(
        name='Example University', window=[2016, 2026],
        departments=[dict(code='EE', coverage='affiliated')]))
    name = 'Alex Example'
    row = dict(name=name, observed='20260101000000', year=2026, half='H1',
               dept='EE', rank='ladder', titles=['Professor'], dept_title=['Professor'],
               kind='main', slot='regular', capture_url='https://example.edu/faculty/',
               sha256='a' * 64, quote=name + ' Professor', homepage=None,
               profile='https://example.edu/faculty/alex')
    point = dict(name=name, decision='accepted', cs_basis=dict(physical_source_only=True),
                 collection_person_id='source-point-alex')
    decisions = [dict(name=name, decision=prior_decision)] if prior_decision else []
    decisions.insert(0 if point_first else len(decisions), point)
    for filename, value in {
        'rows.json': [row],
        'cs-related-review.json': dict(decisions=decisions),
        'census-additions.json': [dict(name=name, collection_person_id='source-point-alex',
                                      profile_url='https://person.example/profile')],
    }.items():
        writable(filename, 'test').write_text(json.dumps(value))
    C.main('test')
    faculty = json.loads(path('census-faculty.json', 'test').read_text())['faculty']
    assert len(faculty) == 1
    assert faculty[0]['is_pi'] is (prior_decision == 'accepted')
    assert faculty[0]['dblp'] == faculty[0]['orcid'] == []
    with gzip.open(path('collection.json.gz', 'test'), 'rt') as f:
        people = json.load(f)['people']
    assert {p['id'] for p in people} == {'test_fac_alex-example', 'source-point-alex'}

"""A reviewed namesake rejection survives a direct faculty-census rebuild."""
import json

import census_build as C
import pytest


@pytest.mark.parametrize('rejected_homepage_orcid', [False, True])
def test_rejected_resolver_and_homepage_cannot_reinfect_census(tmp_path, monkeypatch, rejected_homepage_orcid):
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
        departments=[dict(code='CS', coverage='full')]))
    rejected = 'https://dblp.org/pid/namesake'
    wrong_orcid = '0000-0002-5078-4005'
    owned_orcid = '0000-0001-0000-0001'
    rows = [dict(name=name, observed='20261107000000', year=2026, half='H2',
                 dept='CS', rank='ladder', titles=['Professor'], dept_title=['Professor'],
                 kind='main', slot='regular', capture_url='https://example.edu/faculty/',
                 sha256='a' * 64, quote=name + ' Professor', homepage=None,
                 profile='https://example.edu/faculty/' + name.split()[0])
            for name in ['Alex Example', 'Robin Other']]
    for name, doc in {
        'rows.json': rows,
        'dblp-ids.json': {
            'Alex Example': dict(pid=rejected, basis='homepage_url', orcid=[wrong_orcid]),
            'Robin Other': dict(pid='https://dblp.org/pid/owned', orcid=[owned_orcid])},
        'homepage-identity.json': {
            'Alex Example': dict(dblp=dict(pid=rejected, url='https://example.edu/old',
                                          sha256='b' * 64, quote=rejected),
                                 orcid=([dict(orcid=wrong_orcid)] if rejected_homepage_orcid else [])
                                 + [dict(orcid=owned_orcid)])},
        'census-overrides-school.json': {
            'Alex Example': dict(dblp_drop=[rejected + '/'],
                                 orcid_drop=['https://orcid.org/' + wrong_orcid + '/']
                                 if rejected_homepage_orcid else [])},
    }.items():
        writable(name, 'test').write_text(json.dumps(doc))
    C.main('test')
    census = {r['name']: r for r in json.loads(path('census-faculty.json', 'test').read_text())['faculty']}
    assert census['Alex Example']['dblp'] == []
    assert census['Alex Example']['orcid'] == [owned_orcid]
    assert census['Robin Other']['dblp'] == ['https://dblp.org/pid/owned']
    assert census['Robin Other']['orcid'] == [owned_orcid]
    assert all(r['is_pi'] for r in census.values())

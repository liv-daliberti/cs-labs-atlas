"""Census reviews must re-evaluate a roster candidate without excluding itself."""
import json

import pytest

import cs_related_school as C


def review(tmp_path, monkeypatch, *, source='affiliated_department', departments=None,
           scope='computing', competing=False):
    name = 'Avery Scientist'
    faculty = dict(name=name, is_pi=True, dblp=[], aliases=[], departments=['EE'],
                   sources=[dict(kind='unit_listing:EE', rank='ladder', observed='20260101',
                                 url='https://example.edu/ee', sha256='a' * 64,
                                 quote='Avery Scientist Professor')])
    candidate = dict(name=name, source=source, aliases=[], departments=departments or ['EE'])
    if source == 'dblp_affiliation':
        candidate['dblp'] = 'https://dblp.org/pid/1'
    census = [faculty]
    if competing:
        census.append(dict(faculty, name='Avery Other Scientist', aliases=[name]))
    files = {'census-faculty.json': {'faculty': census}, 'cs-related-candidates.json': [candidate]}
    for filename, value in files.items():
        (tmp_path / filename).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda filename, key=None, **kw: tmp_path / filename)
    monkeypatch.setattr(C.P, 'data_w', lambda filename, key=None, **kw: tmp_path / filename)
    monkeypatch.setattr(C.S, 'get', lambda key: {'identity': {'name_only': 'propose', 'common_surnames': ['scientist']}})
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C, 'hand_evidence', lambda key: {})
    monkeypatch.setattr(C, 'reviewed_pi_basis', lambda key: {})
    monkeypatch.setattr(C, 'reviewed_candidate_dispositions', lambda *args: {})
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: {'present': True})
    monkeypatch.setattr(C, 'share_test', lambda *args: dict(result=scope, ids=[],
                        school_works=10, dblp_indexed=8 if scope == 'computing' else 0,
                        share=.8 if scope == 'computing' else 0))
    C.review('example')
    return json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]


@pytest.mark.parametrize(('scope', 'expected'), [('computing', 'accepted'), ('not_computing', 'faculty_not_computing')])
def test_same_source_roster_candidate_rechecks_computing_scope(tmp_path, monkeypatch, scope, expected):
    result = review(tmp_path, monkeypatch, scope=scope)
    assert result['decision'] == expected
    assert result['faculty_evidence'][0]['url'] == 'https://example.edu/ee'


def test_same_name_metadata_still_requires_identifier_binding(tmp_path, monkeypatch):
    result = review(tmp_path, monkeypatch, source='dblp_affiliation')
    assert result['decision'] == 'pending_identity_collision'
    assert result['source_id'] == 'https://dblp.org/pid/1'


def test_an_unmatched_roster_department_does_not_claim_the_existing_person(tmp_path, monkeypatch):
    assert review(tmp_path, monkeypatch, departments=['ME'])['decision'] == 'pending_identity_collision'


def test_competing_census_identity_remains_held(tmp_path, monkeypatch):
    assert review(tmp_path, monkeypatch, competing=True)['decision'] == 'pending_identity_collision'


def test_explicit_reviewed_punctuation_alias_reconciles_the_existing_census_person():
    census = {'V.S. Subrahmanian': dict(name='V.S. Subrahmanian', aliases=[], dblp=[])}
    candidate = ['V. S. Subrahmanian']
    assert C.census_alias(census, candidate) is None
    reviewed = {'V.S. Subrahmanian': dict(aliases=['V. S. Subrahmanian'])}
    assert C.census_alias(census, candidate, reviewed=reviewed) == 'V.S. Subrahmanian'


def test_reviewed_alias_does_not_overrule_a_conflicting_person_identifier():
    census = {'V.S. Subrahmanian': dict(name='V.S. Subrahmanian', aliases=[],
                                       dblp=['https://dblp.org/pid/1'])}
    reviewed = {'V.S. Subrahmanian': dict(aliases=['V. S. Subrahmanian'])}
    assert C.census_alias(census, ['V. S. Subrahmanian'], dblp='https://dblp.org/pid/2',
                          reviewed=reviewed) is None

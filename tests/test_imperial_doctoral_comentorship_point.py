"""Keep qualified co-mentoring distinct from student registration and career dates."""
import copy
import json

import pytest

import academic_research_responsibility as AR
import imperial_doctoral_comentorship_point as I


def entry():
    return dict(name=I.NAME, unit='imperial', role='Research Fellow (Imperial and City)',
                quote=I.ROLE, url=I.URL, sha256=I.SHA, observed=I.AT,
                ladder=False, appointment_rank='research', source_role_observation_point='2026',
                academic_research_responsibility=dict(format=I.FORMAT, source_name=I.NAME,
                    owned_public_record=copy.deepcopy(I.PUBLIC), academic_role_quote=I.ROLE,
                    imperial_teaching_section_quote=I.TEACHING, point=copy.deepcopy(I.POINT)))


@pytest.fixture
def originals(monkeypatch):
    public = dict(displayName=I.NAME, names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Jonathan'), familyName=dict(value='Passerat-Palmbach')),
        website=dict(websites=[dict(source=I.OID, url=dict(value=I.URL), visibility=dict(visibility='PUBLIC'))]))
    html = dict(header=I.NAME, about=I.ROLE, teaching=I.TEACHING, extra='')

    def original(connection, receipt):
        if receipt == I.PUBLIC:
            return json.dumps(public).encode()
        return ('<div class="portrait-title"><h2>' + html['header'] + '</h2></div>'
                '<section id="about">' + html['about'] + '</section>'
                '<section id="teaching">' + html['teaching'] + '</section>' + html['extra']).encode()

    monkeypatch.setattr(AR, 'original', original)
    return public, html


def test_exact_current_qualified_imperial_headed_comentorship(originals):
    e = entry()
    assert AR.validate('imperial', e, None) == e[I.PROOF]
    e.update(pi=I.NAME, kind=I.KIND, stage2_review=True)
    assert AR.validate('imperial', e, None) == e[I.PROOF]


@pytest.mark.parametrize('field,value', [
    ('name', 'Another Person'), ('unit', 'COMP'), ('role', 'Professor'),
    ('appointment_rank', 'ladder'), ('appointment_rank', 'other'), ('ladder', True),
    ('source_role_observation_point', '2022'), ('source_role_observation_point', '2020'),
    ('observed', '2025-12-15T19:33:27'), ('sha256', 'a' * 64),
    ('url', 'https://another.example/'), ('json_pointer', '/biography'),
    ('quote', 'Senior research scientist at Flashbots'), ('source_year', 2022),
    ('years_listed', [2022, 2026]), ('pi', 'Another Person'), ('pi', I.NAME),
    ('historical_appointment', {}), ('start', '2022'), ('end', '2026'),
    ('lab_units', []), ('sole_ownership', False), ('students', []),
    ('student_ids', []), ('student_registration_institution', 'Imperial College London'),
    ('doctoral_research_mentorship', {}), ('structured_role_observation', {}),
    ('dated_role_observation', {}), ('project_identifier', 'Flashbots'),
])
def test_rejects_rank_date_host_and_student_namespace_loans(originals, field, value):
    e = entry()
    e[field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('field,value', [
    ('source_name', 'Another Person'), ('owned_public_record', {}),
    ('academic_role_quote', 'Research Fellow exclusively at Imperial'),
    ('imperial_teaching_section_quote', I.TEACHING.replace('Imperial College London (UK)', 'City')),
    ('point', dict(date='2022', precision='year', kind='observed_current_role')),
    ('lab_name', 'An invented single PI lab'),
])
def test_requires_exact_owned_current_scoped_proof(originals, field, value):
    e = entry()
    e[I.PROOF][field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('field,value', [
    ('header', 'Another Person'), ('about', 'Corporate senior researcher at Flashbots'),
    ('about', I.ROLE.replace('and City, University of London (CitAI)', '')),
    ('teaching', I.TEACHING.replace('Imperial College London (UK)', 'City')),
    ('teaching', I.TEACHING.split('Vasilis')[0]),
    ('teaching', I.TEACHING.replace('(2022-)', '(2022-2025)')),
    ('extra', '<section id="teaching">Another student</section>'),
    ('extra', '<div class="portrait-title"><h2>Another Person</h2></div>'),
])
def test_requires_one_imperial_heading_and_actual_ongoing_co_mentorship(originals, field, value):
    originals[1][field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', entry(), None)


@pytest.mark.parametrize('change', ['display', 'name', 'privacy', 'website_source', 'website_url', 'website_privacy'])
def test_requires_same_named_public_self_owned_exact_website(originals, change):
    public = originals[0]
    if change == 'display':
        public['displayName'] = 'Another Person'
    elif change == 'name':
        public['names']['givenNames']['value'] = 'Another'
    elif change == 'privacy':
        public['names']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'website_source':
        public['website']['websites'][0]['source'] = 'another-account'
    elif change == 'website_url':
        public['website']['websites'][0]['url']['value'] += '/another'
    else:
        public['website']['websites'][0]['visibility']['visibility'] = 'PRIVATE'
    with pytest.raises(SystemExit):
        AR.validate('imperial', entry(), None)


def test_cannot_apply_to_another_school(originals):
    with pytest.raises(SystemExit):
        I.validate('duke', entry(), None, entry()[I.PROOF])


def test_cannot_call_qualified_basis_ordinary(originals):
    e = entry()
    e.update(pi=I.NAME, kind='ladder_faculty', stage2_review=True)
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)

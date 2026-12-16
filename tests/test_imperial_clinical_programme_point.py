"""Keep the actual clinical research programme distinct from service and ordinary rank."""
import copy
import json

import pytest

import academic_research_responsibility as AR
import imperial_clinical_programme_point as I


def entry():
    return dict(name=I.NAME, unit='imperial', role='Clinical Reader', quote=I.QUOTE,
                url=f'https://orcid.org/{I.OID}/public-record.json', sha256=I.PUBLIC_SHA,
                observed=I.PUBLIC_AT, json_pointer='/biography/biography/value',
                ladder=False, appointment_rank='other', source_role_observation_point='2026',
                academic_research_responsibility=dict(format=I.FORMAT, source_orcid=I.OID,
                    source_name=I.NAME, academic_role_quote=I.ROLE,
                    research_programme_leadership_quote=I.LEADERSHIP, point=copy.deepcopy(I.POINT)))


@pytest.fixture
def public(monkeypatch):
    document = dict(displayName=I.NAME, names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Colin'), familyName=dict(value='Bicknell')),
        biography=dict(visibility=dict(visibility='PUBLIC'), biography=dict(value=(
            'Colin Bicknell is a Consultant Vascular Surgeon and Head of Specialty at the Imperial Vascular Unit, London. '
            + I.QUOTE))))
    monkeypatch.setattr(AR, 'original', lambda connection, receipt: json.dumps(document).encode())
    return document


def test_exact_current_qualified_programme(public):
    e = entry()
    assert AR.validate('imperial', e, None) == e[I.PROOF]
    e.update(pi=I.NAME, kind=I.KIND, stage2_review=True)
    assert AR.validate('imperial', e, None) == e[I.PROOF]


@pytest.mark.parametrize('field,value', [
    ('name', 'Another Bicknell'), ('unit', 'EEE'), ('role', 'Professor'),
    ('appointment_rank', 'ladder'), ('appointment_rank', 'research'), ('ladder', True),
    ('source_role_observation_point', '2008'), ('source_role_observation_point', '2025'),
    ('observed', '2025-12-15T18:29:39'), ('sha256', 'a' * 64),
    ('url', 'https://www.imperial.nhs.uk/consultant'), ('json_pointer', ''),
    ('quote', 'Colin Bicknell Consultant Vascular Surgeon and Head of Specialty'),
    ('source_year', 2008), ('years_listed', [2026]), ('pi', 'Another Person'),
    ('pi', I.NAME), ('historical_appointment', {}), ('start', '2008'),
    ('end', '2026'), ('lab_units', []), ('sole_ownership', False),
    ('students', []), ('student_ids', []), ('doctoral_research_mentorship', {}),
    ('structured_role_observation', {}), ('dated_role_observation', {}),
    ('project_identifier', 'NHS-service'), ('current_project_evidence', {}),
])
def test_rejects_rank_host_time_and_namespace_loans(public, field, value):
    e = entry()
    e[field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('field,value', [
    ('source_orcid', '0000-0000-0000-0000'), ('source_name', 'Another Person'),
    ('academic_role_quote', 'He is a Professor at Imperial College London.'),
    ('research_programme_leadership_quote', 'He is Head of Specialty.'),
    ('point', dict(date='2008', precision='year', kind='observed_current_role')),
    ('lab_name', 'An invented single PI lab'),
])
def test_rejects_changed_responsibility_proof(public, field, value):
    e = entry()
    e[I.PROOF][field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('path,value', [
    (('displayName',), 'Another Person'), (('names', 'givenNames', 'value'), 'Another'),
    (('names', 'familyName', 'value'), 'Person'),
    (('names', 'visibility', 'visibility'), 'PRIVATE'),
    (('biography', 'visibility', 'visibility'), 'PRIVATE'),
    (('biography', 'biography', 'value'), 'Colin Bicknell is a Consultant Vascular Surgeon. ' + I.LEADERSHIP),
    (('biography', 'biography', 'value'), 'Colin Bicknell is a Consultant Vascular Surgeon. ' + I.ROLE),
    (('biography', 'biography', 'value'), 'Colin Bicknell is a Consultant Vascular Surgeon. ' + I.QUOTE.replace('Imperial College London', 'Another University')),
])
def test_requires_actual_owned_public_subject_and_scoped_programme(public, path, value):
    node = public
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', entry(), None)


def test_cannot_apply_to_another_school(public):
    with pytest.raises(SystemExit):
        I.validate('duke', entry(), None, entry()[I.PROOF])


def test_basis_requires_exact_research_kind(public):
    e = entry()
    e.update(pi=I.NAME, kind='ladder_faculty', stage2_review=True)
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)

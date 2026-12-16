"""A named current fellowship programme cannot become a career period or ordinary rank."""
import copy

import pytest

import academic_research_responsibility as AR
import imperial_causal_programme_point as I


def entry():
    return dict(name=I.NAME, unit='imperial', role=I.RANK, quote=I.QUOTE,
                url=I.URL, sha256=I.SHA, observed=I.AT, ladder=False,
                appointment_rank='research', source_role_observation_point='2026',
                academic_research_responsibility=dict(format=I.FORMAT, source_name=I.NAME,
                    owned_header_quote=I.HEADER, academic_role_quote=I.ROLE,
                    programme_leadership_quote=I.LEADERSHIP, programme_name=I.PROGRAMME,
                    point=copy.deepcopy(I.POINT)))


@pytest.fixture
def page(monkeypatch):
    source = dict(header=I.HEADER, rank=I.RANK, body=I.QUOTE, extra='')
    monkeypatch.setattr(AR, 'original', lambda connection, receipt: (
        '<h3 class="author__name">' + source['header'] + '</h3>'
        '<p class="author__bio">' + source['rank'] + '</p>'
        '<section class="page__content"><p>' + source['body'] + '</p></section>' + source['extra']).encode())
    return source


def test_exact_current_qualified_fellowship(page):
    e = entry()
    assert AR.validate('imperial', e, None) == e[I.PROOF]
    e.update(pi=I.NAME, kind=I.KIND, stage2_review=True)
    assert AR.validate('imperial', e, None) == e[I.PROOF]


def test_inline_links_keep_literal_role_and_programme_punctuation(page):
    page['body'] = I.QUOTE.replace('Imperial College London', '<a>Imperial College London</a>').replace(
        I.PROGRAMME, '<a>' + I.PROGRAMME + '</a>')
    assert AR.validate('imperial', entry(), None) == entry()[I.PROOF]


@pytest.mark.parametrize('field,value', [
    ('name', 'Another Russo'), ('unit', 'COMP'), ('role', 'Professor'),
    ('appointment_rank', 'ladder'), ('appointment_rank', 'other'), ('ladder', True),
    ('source_role_observation_point', '2025-03'), ('source_role_observation_point', '2028'),
    ('observed', '2025-12-15T18:56:37'), ('sha256', 'a' * 64),
    ('url', 'https://another-russo.github.io/'), ('json_pointer', '/biography'),
    ('quote', 'I completed my PhD in March 2025.'), ('source_year', 2025),
    ('years_listed', [2026, 2027]), ('pi', 'Another Person'), ('pi', I.NAME),
    ('historical_appointment', {}), ('start', '2026-09'), ('end', '2028-09'),
    ('lab_units', []), ('sole_ownership', False), ('students', []),
    ('student_ids', []), ('doctoral_research_mentorship', {}),
    ('structured_role_observation', {}), ('dated_role_observation', {}),
    ('project_identifier', 'CArLA'), ('current_project_evidence', {}),
])
def test_rejects_rank_date_subject_and_namespace_loans(page, field, value):
    e = entry()
    e[field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('field,value', [
    ('source_name', 'Another Person'), ('owned_header_quote', 'Professor Fabrizio Russo'),
    ('academic_role_quote', 'Research Fellow at Another University'),
    ('programme_leadership_quote', 'I completed a PhD.'),
    ('programme_name', 'CArLA'), ('lab_name', 'A new single PI lab'),
    ('point', dict(date='2025-03', precision='month', kind='observed_current_role')),
])
def test_requires_the_exact_current_fellowship_proof(page, field, value):
    e = entry()
    e[I.PROOF][field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)


@pytest.mark.parametrize('field,value', [
    ('header', 'Dr. Another Russo'), ('rank', 'PhD Student'), ('rank', 'Professor'),
    ('body', I.ROLE), ('body', I.LEADERSHIP),
    ('body', I.QUOTE.replace('Imperial College London', 'Another University')),
    ('body', I.QUOTE.replace('to lead CausAlly', 'to participate in CausAlly')),
    ('body', 'I was a co-investigator and technical lead on CArLA after my PhD.'),
    ('extra', '<h3 class="author__name">Dr. Another Russo</h3>'),
    ('extra', '<section class="page__content">Another subject</section>'),
])
def test_requires_one_own_header_and_same_host_programme(page, field, value):
    page[field] = value
    with pytest.raises(SystemExit):
        AR.validate('imperial', entry(), None)


def test_cannot_apply_to_another_school(page):
    with pytest.raises(SystemExit):
        I.validate('duke', entry(), None, entry()[I.PROOF])


def test_cannot_call_the_basis_ordinary(page):
    e = entry()
    e.update(pi=I.NAME, kind='ladder_faculty', stage2_review=True)
    with pytest.raises(SystemExit):
        AR.validate('imperial', e, None)

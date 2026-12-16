"""Qualified research responsibility cannot borrow a colleague, foreign role or grant interval."""
import copy
import json

import pytest

import academic_research_responsibility as A
import imperial_owned_research_point as I


def document(fmt):
    c = I.CASES[fmt]
    if fmt == I.GROUP:
        return ('<section id="about"><div id="profile"><h2 itemprop="name">' + c['name']
                + '</h2><h3 itemprop="jobTitle">Research Fellow</h3></div><p>' + c['quote']
                + ' His work includes real-time Natural Language Processing.</p></section>')
    return ('<h1 class="hero-name">' + c['name'] + '<span class="hero-degree">, PhD</span></h1>'
            '<p class="hero-role">Royal Society Career Development Fellow, Imperial College London.</p>'
            '<div class="clearfix"><p>' + c['quote'] + ' I also hold separate foreign roles.</p>'
            '<div class="news"><table><tr><th>Jun 21, 2026</th><td>' + c['responsibility']
            + '</td></tr></table></div></div>')


@pytest.fixture(params=[I.GROUP, I.FUNDING])
def case(request, monkeypatch):
    fmt = request.param
    c = I.CASES[fmt]
    public = dict(displayName=c['public_name'], website=dict(websites=[dict(source=c['oid'],
                  sourceName=c['public_name'], visibility=dict(visibility='PUBLIC'), url=dict(value=c['url']))]))
    pages = dict(html=document(fmt), public=public)
    monkeypatch.setattr(A, 'original', lambda connection, receipt: (
        json.dumps(pages['public']).encode() if receipt['url'].startswith('https://orcid.org/')
        else pages['html'].encode()))
    return fmt, pages


def test_preserves_qualified_rank_and_only_observed_responsibility(case):
    fmt, _ = case
    e = I.entry(fmt)
    before = copy.deepcopy(e)
    assert A.validate('imperial', e, None) == e[I.PROOF]
    assert e == before and e['appointment_rank'] == 'research'
    e.update(pi=e['name'], kind=I.CASES[fmt]['kind'], stage2_review=True)
    assert A.validate('imperial', e, None) == e[I.PROOF]


@pytest.mark.parametrize('field,value', [
    ('name', 'A different academic'), ('unit', 'COMP'), ('role', 'Professor'),
    ('ladder', True), ('appointment_rank', 'ladder'), ('appointment_rank', 'other'),
    ('source_role_observation_point', '2024'), ('source_year', 2024), ('years_listed', [2024, 2026]),
    ('start', '2024-01-01'), ('end', '2028-12-31'), ('students', []), ('lab_units', []),
    ('orcid', []), ('dblp', []), ('openalex', []), ('json_pointer', '/biography'),
    ('source_asserted_grant_period', {}), ('sole_ownership', True),
    ('url', 'https://someone-else.example/'), ('sha256', 'a' * 64),
])
def test_rejects_rank_dates_namespace_and_ownership_transfers(case, field, value):
    fmt, _ = case
    e = I.entry(fmt)
    e[field] = value
    with pytest.raises(SystemExit):
        A.validate('imperial', e, None)


@pytest.mark.parametrize('change', ['foreign_role', 'neighbour', 'missing_responsibility', 'changed_person'])
def test_original_same_person_same_host_academic_responsibility_required(case, change):
    fmt, pages = case
    c = I.CASES[fmt]
    if change == 'foreign_role':
        pages['html'] = pages['html'].replace('Imperial College London', 'Elsewhere University')
    elif change == 'neighbour':
        pages['html'] = pages['html'].replace(c['responsibility'], 'Participates in research')
        pages['html'] += '<p>A colleague: ' + c['responsibility'] + '</p>'
    elif change == 'missing_responsibility':
        pages['html'] = pages['html'].replace(c['responsibility'], 'Participates in research')
    else:
        pages['html'] = pages['html'].replace(c['name'], 'Someone Else')
    with pytest.raises(SystemExit):
        A.validate('imperial', I.entry(fmt), None)


@pytest.mark.parametrize('change', ['colleague', 'private', 'other_site', 'proof_interval', 'wrong_kind'])
def test_own_public_identity_and_distinct_proof_must_remain(case, change):
    fmt, pages = case
    e = I.entry(fmt)
    own = pages['public']['website']['websites'][0]
    if change == 'colleague':
        own['source'] = '0000-0000-0000-0000'
    elif change == 'private':
        own['visibility']['visibility'] = 'PRIVATE'
    elif change == 'other_site':
        own['url']['value'] = 'https://someone-else.example/'
    elif change == 'proof_interval':
        e[I.PROOF]['point'] = dict(date='2024', date_quote='2024', precision='year', kind='explicit_role_start')
    else:
        e.update(pi=e['name'], kind='own_group', stage2_review=True)
    with pytest.raises(SystemExit):
        A.validate('imperial', e, None)


def test_personal_award_date_cannot_be_borrowed_from_another_award(monkeypatch):
    html = document(I.FUNDING).replace('Jun 21, 2026', 'Jun 21, 2024')
    monkeypatch.setattr(A, 'ownership', lambda *args: None)
    monkeypatch.setattr(A, 'original', lambda *args: html.encode())
    with pytest.raises(SystemExit):
        A.validate('imperial', I.entry(I.FUNDING), None)


def test_inline_source_links_retain_punctuation_at_boundaries(case):
    fmt, pages = case
    if fmt == I.GROUP:
        pages['html'] = pages['html'].replace('Data Science Institute (DSI)', '<a>Data Science Institute (DSI)</a>').replace('Data Observatory', '<a>Data Observatory</a>')
    else:
        pages['html'] = pages['html'].replace('Royal Society Career Development Fellowship,', '<a>Royal Society Career Development Fellowship</a>,').replace('£707,552', '<strong>£707,552</strong>')
    assert A.validate('imperial', I.entry(fmt), None) == I.entry(fmt)[I.PROOF]

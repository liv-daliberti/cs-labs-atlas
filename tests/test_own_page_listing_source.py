"""A source the census row records as the person's own page proves its year without the name in the quote (owner 2026-12-29)."""
import collections

import pytest

from pihier.periods import own_page_source, pi_listings

PAGE = 'https://anuragbishnoi.example/about/'


def person(quote='I am currently an Assistant Professor at TU Delft.', url=PAGE, observed='2026', **row):
    src = dict(url=url, sha256='9' * 64, quote=quote, kind='unit_listing:TUDELFT', observed=observed)
    base = dict(name='Anurag Bishnoi', aliases=[], years_listed=[2026], sources=[src],
                pi_basis=dict(kind='ladder_faculty', url=PAGE, sha256='9' * 64, quote=quote, observed=observed))
    base.update(row)
    return base


def listings(row):
    return pi_listings(row, {}, collections.Counter())


def test_basis_page_quote_without_the_name_proves_its_year():
    assert set(listings(person())) == {2026}


def test_profile_url_page_counts_too():
    row = person(url='https://homepage.example/zhengxiaolong', quote='哈尔滨工业大学航天学院副教授、博导')
    row['name'], row['pi_basis'], row['profile_url'] = '郑晓龙', {}, 'https://homepage.example/zhengxiaolong'
    assert set(listings(row)) == {2026}


def test_an_archived_own_page_proves_the_capture_year():
    url = 'https://web.archive.org/web/20190525053547id_/https://www.tudelft.example/staff/x/'
    row = person(url=url, quote='he started as an Assistant Professor', observed='20190525')
    row['pi_basis'] = dict(url=url)
    assert set(listings(row)) == {2019}


def test_another_page_still_needs_the_name():
    row = person(url='https://other.example/news')
    assert listings(row) == {}
    assert not own_page_source(row, row['sources'][0])


@pytest.mark.parametrize('quote', [
    'I am a postdoctoral researcher at TU Delft.',
    'I am a PhD student at TU Delft.',
    'I will join TU Delft as an Assistant Professor.',
])
def test_own_page_does_not_waive_the_faculty_and_future_role_guards(quote):
    assert listings(person(quote)) == {}


@pytest.mark.parametrize('field,value', [('sha256', ''), ('observed', ''), ('observed', '20150101')])
def test_own_page_cannot_supply_a_hash_date_or_window(field, value):
    row = person()
    row['sources'][0][field] = value
    assert listings(row) == {}


def test_missing_basis_and_profile_never_match_an_empty_url():
    row = person(url='')
    row['pi_basis'] = {}
    assert not own_page_source(row, row['sources'][0])


@pytest.mark.parametrize('quote', [
    'Before joining UMass Amherst, he worked as an assistant professor at Singapore Management University.',
    'member，ICICSP 2024、2025组委会Publicity Chair。',
    'Business Address Rutgers University, Department of Management Science',
    'University of Illinois at Urbana-Champaign, Department of Linguistics, Department of Computer Science',
    '2014 - 2018 Assistant Professor, Delft University of Technology',
    '2019.01-2023.06 哈尔滨工业大学 副教授',
    'Professor Emeritus, TU Delft',
    '曾任哈尔滨工业大学教授',
    'In 2007 I moved to University College London and became a full professor. I moved to EPFL in 2019',
    'Associate Professor, 8/2018-7/2022, Department of Electronic Engineering',
])
def test_own_page_quote_must_state_a_present_faculty_rank(quote):
    assert listings(person(quote)) == {}


@pytest.mark.parametrize('quote', [
    '2016 - present Associate Professor, Delft University of Technology',
    '2023.01 - 至今 哈尔滨工业大学（威海） 计算机科学与技术学院 特聘副教授、副教授',
    '北京大学信息科学技术学院计算机科学技术系助理教授，博导',
    'Associate Professor',
])
def test_own_page_present_rank_statements_count(quote):
    assert set(listings(person(quote))) == {2026}


ORCID = 'https://orcid.org/0000-0001-0000-0000/affiliationGroups.json'


def orcid_person(date, observed):
    row = person(quote='Associate Professor', url=ORCID, observed=observed)
    row['profile_url'], row['pi_basis'] = ORCID, {}
    row['sources'][0]['structured_role_observation'] = dict(format='orcid_self_entered_institution_employment_end', date=date)
    return row


def test_an_orcid_role_is_dated_by_its_own_date_not_the_fetch():
    assert listings(orcid_person('2017-06-30', '2026-12-15T17:29:55')) == {}   # ended 2017, fetched 2026
    assert set(listings(orcid_person('2026-01-13', '20260113'))) == {2026}


def test_an_orcid_role_without_a_structured_date_does_not_count():
    row = orcid_person('2026-01-13', '20260113')
    del row['sources'][0]['structured_role_observation']
    assert listings(row) == {}


def test_a_cv_line_needs_a_present_marker():
    cv = 'https://example.github.io/QingLing2025.pdf'
    row = person(quote='Associate Professor Department of Automation, University of Science and Technology of China', url=cv)
    row['pi_basis'] = dict(url=cv)
    assert listings(row) == {}
    row['sources'][0]['quote'] = 'Professor, School of Automation, Sun Yat-Sen University, 2017.12-Present'
    assert set(listings(row)) == {2026}

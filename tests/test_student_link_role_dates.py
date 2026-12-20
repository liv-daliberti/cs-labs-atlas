"""Mixed student/staff records retain the dates of each role when linking papers."""
from collections import Counter, defaultdict
from types import SimpleNamespace

import pytest

from pihier import links


def member():
    return dict(person='member', name='Dan Member', roles=['phd', 'staff'], relations=[
        dict(role='phd', years=[2017], sources=[]),
        dict(role='staff', years=[2026], sources=[]),
    ])


def test_later_staff_role_does_not_extend_student_window():
    assert links.near_relation(member(), 2018)
    assert not links.near_relation(member(), 2026)


@pytest.mark.parametrize('year,expected', [(2017, True), (2022, True), (2026, False)])
def test_unaffiliated_byline_uses_student_episode(tmp_path, year, expected):
    ctx = SimpleNamespace(school='example', here=tmp_path, n=Counter(), pls=defaultdict(list),
        stu={'Example PI': {'member': member()}},
        rows=[dict(pi='Example PI', work='work', oa='W1', year=year,
                   byline=['Example PI', 'Dan Member'],
                   _bylines=[(['Example PI', 'Dan Member'], [])])])
    links.link_students(ctx)
    assert bool(ctx.sp) is expected


@pytest.mark.parametrize('role', ['staff', 'research_scientist', 'research_engineer', 'postdoc', 'member'])
def test_nonstudent_members_do_not_gain_student_links(tmp_path, role):
    person = member()
    person.update(roles=[role], relations=[dict(role=role, years=[2026], sources=[])])
    ctx = SimpleNamespace(school='example', here=tmp_path, n=Counter(), pls=defaultdict(list),
        stu={'Example PI': {'member': person}},
        rows=[dict(pi='Example PI', work='work', oa='W1', year=2026,
                   byline=['Example PI', 'Dan Member'],
                   _bylines=[(['Example PI', 'Dan Member'], ['Dan Member'])])])
    links.link_students(ctx)
    assert ctx.sp == []


def test_legacy_unlabelled_relations_keep_their_window():
    person = member()
    person['relations'] = [dict(years=[2017])]
    assert links.near_relation(person, 2018)
    assert not links.near_relation(person, 2026)


def test_contested_doctoral_title_preserves_group_observation_without_extending_student_period():
    person = dict(name='Dan Member', roles=['phd_alumnus', 'member'], relations=[
        dict(role='phd_alumnus', years=[2020], sources=[]),
        dict(role='member', years=[2026], student_period_unproven=True, sources=[dict(
            quote='Dan Member Doctoral Assistant', url='https://example.edu/team', sha256='1' * 64)]),
    ])
    assert links.student_relation_years(person) == [2020]
    assert links.near_relation(person, 2021)
    assert not links.near_relation(person, 2026)
    assert person['relations'][1]['years'] == [2026]


def test_only_unproven_student_period_does_not_become_an_unrestricted_window():
    person = dict(name='Dan Member', roles=['member'], relations=[
        dict(role='member', years=[2026], student_period_unproven=True, sources=[]),
    ])
    assert not links.near_relation(person, 2026)
    assert not links.near_relation(person, 2020)


def test_legacy_undated_relation_keeps_its_existing_contract():
    assert links.near_relation(dict(roles=['phd'], relations=[dict(role='phd', years=[])]), 2026)


def disputed_member():
    return dict(person='member', name='Dan Member', roles=['member'], relations=[dict(
        type='researched_membership', role='member', years=[2026], student_period_unproven=True,
        sources=[dict(url='https://example.edu/team', sha256='1' * 64, quote='Dan Member Doctoral Assistant')])])


def run_links(tmp_path, person, year=2026, route='unaffiliated'):
    row=dict(pi='Example PI', work='work', oa='W1', year=year, byline=['Example PI','Dan Member'],
             _bylines=[(['Example PI','Dan Member'], ['Dan Member']if route=='school'else[])])
    pls=defaultdict(list)
    if route=='collection':pls['member']=[dict(work='work',status='accepted')]
    ctx=SimpleNamespace(school='example',here=tmp_path,n=Counter(),pls=pls,
                        stu={'Example PI':{'member':person}},rows=[row])
    links.link_students(ctx)
    return ctx.sp


@pytest.mark.parametrize('route', ['unaffiliated','school','collection'])
@pytest.mark.parametrize('quote', ['Dan Member Doctoral Assistant','PhD Students: Dan Member'])
def test_disputed_title_alone_cannot_enter_any_student_link_route(tmp_path, route, quote):
    person=disputed_member()
    person['relations'][0]['sources'][0]['quote']=quote
    assert not links.student_role_ok(person)
    assert not links.student_link_role_eligible(person)
    assert run_links(tmp_path,person,route=route)==[]
    person['relations'][0].pop('student_period_unproven')
    assert run_links(tmp_path,person,route=route)


def test_known_historical_student_keeps_valid_links_and_their_proven_evidence(tmp_path):
    person=disputed_member()
    source=dict(url='https://example.edu/alumni',sha256='2'*64,quote='Dan Member, PhD 2020')
    person['roles'].append('phd_alumnus')
    person['relations'].insert(0,dict(type='researched_membership',role='phd_alumnus',years=[2020],sources=[source]))
    assert links.student_role_ok(person)
    result=run_links(tmp_path,person,year=2021)
    assert len(result)==1 and result[0]['relation_source']['sha256']==source['sha256']
    assert run_links(tmp_path,person,year=2027)==[]


def test_disputed_title_cannot_supply_a_student_role_to_a_trusted_staff_episode(tmp_path):
    person=disputed_member()
    person['roles'].append('phd')
    person['relations'].append(dict(role='staff',years=[2024],sources=[]))
    assert not links.student_link_role_eligible(person)
    assert run_links(tmp_path,person,route='school')==[]

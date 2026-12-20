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

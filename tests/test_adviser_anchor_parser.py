"""The advising-sentence parser of identity.adviser_anchor_basis (D-0007 rule 1803966d): a source that states the PI as adviser must be read
whatever the title punctuation or the thesis-record layout (Georgia Tech 2026-11-18 replay: 'advised by Prof. X', DSpace 'Advisor(s) A; B', 'Chair, Advisor')."""
import json

import pytest

from pihier import identity as ID

SHA = 'a' * 64


def basis(quote, pi_names, student='Some Student'):
    rel = ID.ADVISER_RELATIONS if isinstance(ID.ADVISER_RELATIONS, (set, frozenset, list, tuple)) else ['researched_advising']
    rtype = sorted(rel)[0] if rel else 'researched_advising'
    member = dict(name=student, aliases=[], relations=[dict(type='researched_advising' if 'researched_advising' in rel else rtype, role='phd', years=[2020, 2024],
                                                            sources=[dict(url='https://example.org/x', sha256=SHA, quote=quote)])])
    return ID.adviser_anchor_basis('PI', member, pi_names, {})


@pytest.mark.parametrize('quote,pi', [
    ('Some Student is a PhD student, advised by Prof. Ümit V. Çatalyürek.', ['Ümit V. Çatalyürek']),
    ('Some Student is supervised by Prof. Bo Zhu at Georgia Tech.', ['Bo Zhu']),
    ('Some Student is advised by C. Karen Liu.', ['C. Karen Liu', 'Karen Liu']),
])
def test_titles_and_initials_do_not_cut_the_adviser_name(quote, pi):
    assert (basis(quote, pi) or {}).get('basis') == 'literal_named_supervision'


def test_a_bare_roster_line_still_gives_no_basis():
    assert basis('PhD Students: Some Student (Ph.D 2021)', ['Bo Zhu']) is None
    assert basis('Some Student is advised by Prof. Someone Else.', ['Bo Zhu']) is None


def test_flattened_dspace_advisor_field_and_committee_chair_line_are_read():
    dspace = 'Title X | Advisor(s) Rozell, Christopher; Clifford, Gari D. | Date 2020 | Department Biomedical Engineering'
    assert (basis(dspace, ['Gari D. Clifford', 'Gari Clifford']) or {}).get('basis') == 'literal_named_supervision'
    chair = 'Committee: Dr. Irfan Essa, IC, Chair, Advisor; Dr. Someone Else, ECE'
    assert (basis(chair, ['Irfan Essa']) or {}).get('basis') == 'literal_named_supervision'


@pytest.mark.parametrize('value,pi', [
    ('Finn Kydland\nAlan Montgomery', 'Alan Montgomery'),
    ('First Adviser\nGraham Neubig\nAnother Adviser', 'Graham Neubig'),
    ('First Adviser\nLei Li', 'Lei Li'),
    ('Other Person\nÜmit V. Çatalyürek', 'Ümit V. Çatalyürek'),
])
def test_selected_json_adviser_value_is_decoded_before_name_matching(value, pi):
    quote = json.dumps(dict(name='Advisor(s)', value=value), ensure_ascii=True)
    assert ID._selected_json_advisers(quote) == [value]
    assert (basis(quote, [pi]) or {}).get('basis') == 'literal_named_supervision'
    assert basis(quote, ['Different Person']) is None


def test_json_adviser_parser_reads_selected_values_not_settings_options():
    quote = json.dumps(dict(name='Advisor(s)', value='Other Person', settings=dict(options=['Alan Montgomery'])))
    assert ID._selected_json_advisers(quote) == ['Other Person']
    assert basis(quote, ['Alan Montgomery']) is None
    assert ID._selected_json_advisers('{"name":"Advisor(s)","value":"unterminated') == []
    assert ID._selected_json_advisers('{"name":"Advisor(s)","value":["Alan Montgomery"]}') == []


def history_member(quote):
    return dict(name='Some Student', roles=['member'], relations=[dict(
        type='researched_membership', role='member', years=[], student_period_unproven=True,
        sources=[dict(url='https://example.org/x', sha256=SHA, quote=quote, names_pi=True)])])


def test_verified_undated_advising_history_does_not_create_a_student_window():
    from pihier import links
    member = history_member(json.dumps(dict(name='Advisor(s)', value='Other Person\nAlan Montgomery')))
    assert ID.adviser_anchor_basis('PI', member, ['Alan Montgomery'], {})
    assert not links.student_role_ok(member)
    assert not links.student_link_role_eligible(member)
    assert links.student_relation_years(member) == []
    assert not links.near_relation(member, 2026)


@pytest.mark.parametrize('kind', ['unverified', 'programme', 'weak', 'other_adviser', 'generic_degree', 'explicit_membership'])
def test_history_anchor_still_requires_verified_research_advising(kind):
    member = history_member(json.dumps(dict(name='Advisor(s)', value='Other Person\nAlan Montgomery')))
    relation = member['relations'][0]
    claims = {}
    if kind == 'unverified':
        relation['unverified_legacy_context'] = True
    elif kind == 'programme':
        relation['sources'][0]['quote'] = 'Some Student Program: Masters Email x Academic Advisor: Alan Montgomery'
    elif kind == 'weak':
        relation['weak'] = 'program_adviser'
    elif kind == 'other_adviser':
        relation['sources'][0]['names_pi'] = False
    elif kind == 'generic_degree':
        relation['sources'][0]['quote'] = 'PhD Students: Some Student'
    else:
        key = ID._adviser_source_key(relation['sources'][0])
        claims[('PI', 'Some Student', key)] = 'explicit_reviewed_membership'
    assert ID.adviser_anchor_basis('PI', member, ['Alan Montgomery'], claims) is None

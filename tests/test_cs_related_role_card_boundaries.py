"""A real postfix Professor title must survive card furniture and DOM boundaries."""
import pytest

import cs_related_school as C


def evidence(text, name):
    return C.faculty_evidence([('EE', 'https://university.example/faculty', 'a' * 64,
                                '20260101', text)], [name])


@pytest.mark.parametrize('tail', [
    'Office National Nano Fab Center (E19) 316',
    'Laboratory Integrated Circuit Systems',
    'Building Electrical Engineering',
    'Location National Research Center',
])
def test_post_title_furniture_is_not_another_person(tail):
    rows = evidence('Park, In-Cheol Position Professor ' + tail, 'In-Cheol Park')
    assert len(rows) == 1 and rows[0]['ladder']
    assert rows[0]['quote'] == 'Park, In-Cheol Position Professor'


@pytest.mark.parametrize('tail', ['Contact Information', 'Contact Faculty Services'])
def test_ambiguous_contact_heading_requires_a_single_person_profile(tail):
    text = 'Park, In-Cheol Position Professor ' + tail
    assert not evidence(text, 'In-Cheol Park')
    rows = C.faculty_evidence([('EE', 'https://university.example/profile', 'a' * 64,
                               '20260101', text)], ['In-Cheol Park'], single_person=True)
    assert len(rows) == 1 and rows[0]['ladder']
    assert rows[0]['quote'] == 'Park, In-Cheol Position Professor'


def bounded(html):
    flat = C.W.flat(C.W.extract.blocks(html.encode(), 'text/html', 'https://university.example/faculty'))
    text = C.directory_entry_text(html, 'https://university.example/faculty', flat)
    assert text
    return flat, text


def test_people_list_keeps_a_postfix_rank_in_its_own_card():
    html = '''<ul class="people-list">
    <li><a class="con-box"><div class="con-txt"><strong class="tit">Jay H. Lee (이재형)</strong><p>Professor</p></div></a></li>
    <li><a class="con-box"><div class="con-txt"><strong class="tit">Jinwoo Lee</strong><p>Associate Professor</p></div></a></li>
    </ul>'''
    original, text = bounded(html)
    rows = evidence(text, 'Jay H. Lee')
    assert len(rows) == 1 and rows[0]['ladder']
    assert rows[0]['quote'] == 'Jay H. Lee (이재형) Professor'
    assert rows[0]['quote'] in original
    assert evidence(text, 'Jinwoo Lee')[0]['ladder']


def test_same_card_true_prefixed_next_person_is_still_rejected():
    html = '<ul class="people-list"><li>Dr Chao Li Professor Benedikt Loewe</li></ul>'
    _, text = bounded(html)
    assert not evidence(text, 'Chao Li')


def test_unbounded_next_person_guard_is_unchanged():
    assert not evidence('Dr Chao Li Professor Benedikt Loewe', 'Chao Li')
    assert not evidence('Imre Leader Dr Kaisey Mandel Professor', 'Imre Leader')


@pytest.mark.parametrize('role', ['Research Scientist', 'Research Associate', 'Research Assistant',
                                 'Postdoctoral Fellow', 'Senior Research Scientist', 'Staff', 'Research Engineer',
                                 'Office National Lab Position Research Scientist', 'Office E3 Research Associate'])
def test_contact_label_cannot_unlock_a_later_person_rank(role):
    text = f'Alex Smith {role} Bob Jones Professor Office National Nano Fab Center'
    assert not evidence(text, 'Alex Smith')
    assert evidence(text, 'Bob Jones')[0]['ladder']


@pytest.mark.parametrize('role', ['Research Professor', 'Research Associate Professor', 'Research Assistant Professor'])
def test_own_research_professor_rank_remains_available_for_reviewed_group_basis(role):
    rows = evidence(f'Alex Smith {role} Office National Nano Fab Center', 'Alex Smith')
    assert len(rows) == 1 and not rows[0]['ladder']
    assert rows[0]['quote'] == 'Alex Smith ' + role


@pytest.mark.parametrize('title', ['Research Professor', 'Professor Emeritus', 'Adjunct Professor'])
def test_card_boundary_does_not_promote_non_ladder_rank(title):
    html = f'<ul class="people-list"><li>Alex Smith {title}</li><li>Bob Jones Professor</li></ul>'
    _, text = bounded(html)
    rows = evidence(text, 'Alex Smith')
    assert rows and not rows[0]['ladder']

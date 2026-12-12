import pytest

import listing_formats as F
import listing_rows as R


def section(group, name='Ada Able', title='Professor of Statistics', extra=''):
    return (f'<h2>{group}</h2><div class="views-view-grid"><div class="bux-person">'
            f'<div class="bux-person__name"><a href="/people/able.1">{name}</a></div>'
            f'<div class="bux-person__details">{title}</div>{extra}</div></div>')


@pytest.mark.parametrize('group,title,rank', [
    ('Chair, Faculty', 'Professor of Statistics, Department Chair', 'ladder'),
    ('Faculty', 'Assistant Professor of Statistics', 'ladder'),
    ('Faculty', 'Professor of Teaching Practice', 'teaching'),
    ('Emeriti (in residence)', 'Professor of Statistics', 'emeritus'),
    ('Courtesy Faculty', 'Professor of Statistics (by courtesy)', 'courtesy'),
    ('Courtesy Faculty', 'Professor of Statistics', 'courtesy'),
    ('Lecturers', 'Senior Lecturer', 'lecturer'),
])
def test_own_title_and_literal_section_determine_rank(group, title, rank):
    html = section(group, title=title)
    row, = F.osu_stat_bux_people(html)
    assert row['titles'] == [title, group]
    assert row['profile'] == '/people/able.1'
    assert R.rank_of(row['titles'], {'teaching': r'professor\s+of\s+teaching\s+practice'}) == rank
    assert R.quote_of(F.clean(html), row, html) == f'Ada Able [...] {title} [...] {group}'


@pytest.mark.parametrize('group', ['Staff', 'Graduate Students', 'Unknown Faculty Category'])
def test_other_sections_cannot_borrow_a_faculty_role(group):
    assert F.osu_stat_bux_people(section(group)) == []


def test_biography_and_contacts_cannot_supply_an_academic_position():
    html = section('Faculty', title='Research Assistant', extra='<p>Works with Professor Bob Baker</p>')
    assert F.osu_stat_bux_people(html) == []
    html = section('Faculty', extra='<p>private@example.edu</p><p>Biography of Professor Bob Baker</p>')
    row, = F.osu_stat_bux_people(html)
    assert 'private@' not in R.quote_of(F.clean(html), row, html)
    assert 'Bob Baker' not in str(row)


def test_missing_own_heading_does_not_inherit_an_unrelated_section():
    html = '<div class="views-view-grid"><div class="bux-person">Professor Ada Able</div></div>'
    assert F.osu_stat_bux_people(html) == []

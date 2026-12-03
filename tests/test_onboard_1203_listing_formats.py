"""Original December 3 roster fragments retain explicit roles and reject contact furniture."""
from pathlib import Path

import pytest

import listing_formats as F

FIXTURES = Path(__file__).parent / 'fixtures' / 'onboard-1203'


@pytest.mark.parametrize(('fmt', 'name', 'role'), [
    ('tau_phonebook', 'David Amar', 'Dr.'),
    ('tau_researcher_tiles', 'Felix Abramovich', 'Prof.'),
    ('stonybrook_department_cards', 'Mohammad Javad Amiri', 'Assistant Professor'),
    ('northwestern_mccormick_faculty', 'Samir Khuller', 'Professor of Computer Science'),
    ('northwestern_people_articles', 'Beth Andrews', 'Associate Professor of Statistics and Data Science'),
    ('rutgers_joomla_faculty', 'Mridul Aanjaneya', 'Associate Professor'),
    ('rutgers_engineering_faculty', 'Waheed U. Bajwa', 'Professor'),
    ('uva_datascience_teasers', 'Aaron Abrams', 'Professor of Data Science'),
    ('umass_cics_directory_cards', 'W. Richards Adrion', 'Professor Emeritus'),
    ('ucr_profile_embed_cards', 'Nael Abu-Ghazaleh', 'Professor'),
])
def test_real_roster_fragments(fmt, name, role):
    html = (FIXTURES / f'{fmt}.html').read_text()
    _, rows = F.parse(html, fmt)
    row = next(row for row in rows if row['name_listed'] == name)
    assert role in row['titles']
    assert all('@' not in str(r) and 'mailto:' not in str(r) and 'Phone' not in str(r) for r in rows)


def test_staff_and_unlabelled_people_are_not_promoted_to_faculty():
    html = '<div class="person--card-long"><div class="person__title">Example Person</div><div class="person__role">Department Administrator</div></div>'
    assert not F.umass_cics_directory_cards(html)
    assert not F.ucr_profile_embed_cards('<app-profile-card><h5>Example Person</h5></app-profile-card>')


def test_tau_keeps_emeritus_heading_without_changing_the_printed_title():
    html = '<h3>Professors Emeriti</h3><table class="tau-person-results-table"><tbody><tr><td><a href="/profile/example">Prof. Example Person</a></td><td>555-1234</td></tr></tbody></table>'
    row, = F.tau_phonebook(html)
    assert row['titles'] == ['Prof.', 'Professors Emeriti']
    assert row['quote_parts'] == ['Prof. Example Person', 'Professors Emeriti']


def test_stonybrook_preserves_bare_names_under_an_explicit_faculty_category():
    html = '<section class="dept-faculty-directory__panel"><h3 class="dept-faculty-directory__group-title">Adjunct Faculty</h3><article class="dept-faculty-directory__card"><span class="dept-faculty-directory__name">Example Person</span></article></section>'
    row, = F.stonybrook_department_cards(html)
    assert row['titles'] == ['Adjunct Faculty']
    assert row['quote_parts'] == ['Example Person', 'Adjunct Faculty']


def test_ucr_blank_position_field_does_not_drop_a_printed_teaching_appointment():
    html = '<app-profile-card><div class="header-details"><h5>Example Person</h5><ul><li> </li><li>Assistant Professor of Teaching</li></ul></div></app-profile-card>'
    row, = F.ucr_profile_embed_cards(html)
    assert row['titles'] == ['Assistant Professor of Teaching']
    assert row['quote_parts'] == ['Example Person', 'Assistant Professor of Teaching']


@pytest.mark.parametrize(('fmt', 'name', 'role'), [
    ('uva_cs_legacy_faculty', 'Connelly Barnes', 'Assistant Professor, Computer Science'),
    ('uva_ece_legacy_faculty', 'Scott T. Acton', 'Professor and Director, VIVA'),
    ('uva_sys_legacy_faculty', 'Reid Bailey', 'Associate Professor'),
])
def test_uva_historical_faculty_fragments(fmt, name, role):
    rows = F.parse((FIXTURES / f'{fmt}.html').read_text(), fmt)[1]
    row = next(r for r in rows if r['name_listed'] == name)
    assert role in row['titles']
    assert all('@' not in str(r) and '434.' not in str(r) and 'Office:' not in str(r) for r in rows)


def test_uva_award_footnotes_and_future_hire_announcements_are_not_current_names():
    html = '<table><td><h3>Current Example<sub>3</sub></h3><p><i>Assistant Professor</i></p></td><td><h3>Future Example {starting August 2017}</h3><p><i>Assistant Professor</i></p></td></table>'
    row, = F.uva_cs_legacy_faculty(html)
    assert row['name_listed'] == 'Current Example'
    assert row['titles'] == ['Assistant Professor']


def test_rutgers_role_fields_do_not_include_a_research_building_contact_field():
    html = '<div class="newsinfo"><h2 class="newstitle">Example Person</h2><span class="detail_jfield_text detail_jfield_76"><span class="detail_data">Associate Professor</span></span><span class="detail_jfield_text detail_jfield_67"><span class="detail_data">Research Tower 555</span></span></div>'
    row, = F.rutgers_joomla_faculty(html)
    assert row['titles'] == ['Associate Professor']
    assert '555' not in str(row)

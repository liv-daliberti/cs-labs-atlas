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


@pytest.mark.parametrize(('school', 'title', 'expected'), [
    ('nju', '教授', 'ladder'), ('nju', '副教授', 'ladder'),
    ('nju', '准聘副教授（特聘研究员）', 'ladder'),
    ('nju', '副教授、高级工程师', 'ladder'),
    ('nju', '助理研究员', 'research'),
    ('nju', '离退休人员', 'emeritus'), ('nju', '讲师（专职科研）', 'lecturer'),
    ('snu', '교수', 'ladder'), ('snu', '조교수', 'ladder'),
    ('snu', '전직교수', 'other'), ('snu', '명예교수', 'emeritus'),
    ('snu', '연구교수', 'research'), ('snu', '초빙교수', 'adjunct'),
    ('cas', '客座博导', 'visiting'),
    ('northwestern', 'Assistant Professor of Instruction', 'teaching'),
    ('rutgers', 'Professor of Professional Practice', 'teaching'),
    ('umass', 'Senior Teaching Faculty', 'teaching'),
    ('tum', 'Professorinnen und Professoren', 'ladder'),
    ('technion', 'Associate Professors (Joint Affiliation with The Faculty of Computer Science)', 'ladder'),
])
def test_school_rank_classes_preserve_non_ladder_guards(school, title, expected):
    import listing_rows as R
    import school_config as S
    assert R.rank_of([title], S.get(school)['census']['rank_words']) == expected


def test_waterloo_postnominals_do_not_merge_distinct_people():
    import census_build as C
    import listing_rows as R
    names = ['Kankar Bhattacharya', 'Magdy Salama', 'Shesha Jayaram']
    html = ''.join('<div class="custom-listing-page clearfix"><h2 class="anchor-name"><a href="/people/' + str(i) + '">' + n + ', FIEEE, PEng</a></h2><div class="field-name-field-profile-title"><div class="field-item">Professor</div></div></div>' for i, n in enumerate(names))
    entries = F.uwaterloo_people_profiles(html)
    assert [e['name_listed'] for e in entries] == names
    assert all(e['quote_name'].endswith(', FIEEE, PEng') for e in entries)
    groups = C.merge_people([dict(name=R.given_first(e['name_listed']), observed='20160101') for e in entries])
    assert len(groups) == 3


def test_tau_printed_alias_and_retirement_do_not_become_name_tokens():
    html = '<table class="tau-person-results-table"><tbody><tr><td><a href="/person/1">Prof. Dan[Dan Halperin] Halperin Retired</a></td></tr></tbody></table>'
    row, = F.tau_phonebook(html)
    assert row['name_listed'] == 'Dan Halperin'
    assert row['titles'] == ['Prof.', 'Retired']
    assert row['quote_parts'] == ['Prof. Dan[Dan Halperin] Halperin Retired', 'Retired']
    import listing_rows as R
    assert R.quote_of('Prof. Dan[Dan Halperin] Halperin Retired', row)


def test_northwestern_secondary_appointment_does_not_change_primary_rank():
    import listing_rows as R
    html = '<div class="faculty-info"><h3><a href="/person/1">Example Person</a></h3><p>Assistant Professor of Computer Science and (by courtesy) Electrical and Computer Engineering</p></div>'
    row, = F.northwestern_mccormick_faculty(html)
    assert R.listing_rank(row['titles'], [t for t in row['titles'] if 'Computer Science' in t]) == 'ladder'
    assert R.listing_rank(row['titles'], [t for t in row['titles'] if 'Electrical' in t]) == 'courtesy'
    assert row['quote_parts'][1].endswith('and (by courtesy) Electrical and Computer Engineering')
    assert R.quote_of('Example Person ' + row['quote_parts'][1], row)


def test_ucr_past_visiting_award_does_not_override_current_professorship():
    html = '<app-profile-card><div class="header-details"><h5>Example Person</h5><ul><li>Professor of Mathematics</li><li>Infosys Visiting Chair Professor, 2019-2023</li></ul></div></app-profile-card>'
    row, = F.ucr_profile_embed_cards(html)
    assert row['titles'] == ['Professor of Mathematics']
    assert row['quote_parts'][-1] == 'Infosys Visiting Chair Professor, 2019-2023'


def test_waterloo_jurisdiction_is_part_of_credential_not_name():
    assert F._uwaterloo_name('Karim Karim, PEng (British Columbia)')['name_listed'] == 'Karim Karim'
    assert F._uwaterloo_name('Paul Ward, PEng(New Brunswick)')['name_listed'] == 'Paul Ward'


def test_iscas_en_spaces_separate_people_not_whole_lines():
    html = '<html><head><title>研究员</title></head><body><div id="xlmain"><div class="text"><p>程冬超\u2002程亮\u2002慈轶为</p></div></div></body></html>'
    assert [r['name_listed'] for r in F.cas_text_names(html)] == ['程冬超', '程亮', '慈轶为']


def test_mpg_director_honorific_stays_in_the_rank_and_source_quote():
    import listing_rows as R
    import school_config as S
    html = '<div class="department_overview"><div class="department_number">D1</div><div class="department_title"><h1>Algorithms</h1><a href="/person/1">Prof. Dr. Example Person</a></div></div>'
    row, = F.mpg_inf_departments_2017(html)
    assert row['name_listed'] == 'Example Person'
    assert row['titles'] == ['D1 Algorithms', 'Prof.']
    assert R.rank_of(row['titles'], S.get('mpg')['census']['rank_words']) == 'ladder'
    assert R.quote_of('D1 Algorithms Prof. Dr. Example Person', row)


def test_mpg_local_director_is_separate_from_external_affiliated_professor():
    import listing_rows as R
    import school_config as S
    html = '<p><strong><a class="external" href="/person/1">Example Person</a></strong> is a scientific director at MPI-SP, and affiliated professor at Another University.</p>'
    row, = F.mpg_sp_faculty_bios(html)
    assert row['titles'] == ['is a scientific director at MPI-SP']
    assert R.rank_of(row['titles'], S.get('mpg')['census']['rank_words']) == 'ladder'
    assert 'affiliated professor' in row['quote']


def test_mpg_former_departments_and_groups_do_not_prove_dated_appointments():
    old = '<div class="department_overview"><div class="department_number">AG2</div><div class="department_title"><h1><a title="Former Department 2: Programming Logics">Programming Logics</a></h1><a href="/alumni/person">Prof. Dr. Former Person</a></div></div>'
    new = '<div class="department-header department-header--former"><div class="department-header__number">AG2</div><div class="department-header__title">Programming Logics</div><div class="department-header__director">Prof. Dr. Former Person</div></div>'
    assert F.mpg_inf_departments_2017(old) == []
    assert F.mpg_inf_departments_2022(new) == []
    active = '<div class="department_overview"><div class="department_number">RG1</div><div class="department_title"><h1>Logic</h1><a href="/person">Prof. Dr. Active Person</a></div></div><table class="contenttable"><tr><td>Biology (former group)</td><td><a href="/alumni/group">Dr. Former Grouphead</a></td></tr></table>'
    row, = F.mpg_inf_departments_2017(active)
    assert row['name_listed'] == 'Active Person'
    assert row['division'] == 'Research group leader'


def test_opaque_source_person_transport_migrations_preserve_identity_queries():
    import census_build as C
    rows = [dict(name='김교수', profile=url, observed='20260101') for url in [
        'http://cse.snu.ac.kr:80/professor/%EA%B9%80%EA%B5%90%EC%88%98',
        'https://cse.snu.ac.kr/professor/김교수/',
    ]]
    assert len(C.merge_people(rows)) == 1
    ids = [dict(name='김교수', profile='https://ece.snu.ac.kr/person?profid=' + person, observed='20260101')
           for person in ['p001', 'p002']]
    assert len(C.merge_people(ids)) == 2
    assert C.person_pointer('https://example.edu/person#a') != C.person_pointer('https://example.edu/person#b')

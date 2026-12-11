import json

import listing_formats as F
from listing_rows import quote_of, rank_of


def test_ncsu_keeps_faculty_without_contacts_students_or_duplicate_cards():
    faculty = '<div class="person-card__info-container"><a class="name" href="/people/a">Ada Able</a><p class="title">Associate Professor</p><a href="mailto:a@u.edu">a@u.edu</a></div>'
    student = faculty.replace('Ada Able', 'Stu Dent').replace('Associate Professor', 'Graduate Student')
    administrator = faculty.replace('Ada Able', 'Admin Name').replace('Associate Professor', 'Director of Faculty Grants')
    rows = F.ncsu_faculty_cards(faculty + student + faculty + administrator)
    assert len(rows) == 1
    assert rows[0]['name_listed'] == 'Ada Able'
    assert '@' not in json.dumps(rows)


def test_brown_cs_uses_section_context_for_emeritus_and_omits_postdocs():
    card = '<li id="a"><ul><li class="profile-name">Ada Able</li><li class="profile-title">Professor of Computer Science</li><li class="profile-office">Room 123</li></ul></li>'
    html = '<div id="content"><h2 class="role-heading">Emeritus</h2><ul class="profile-list">' + card + '</ul><h2 class="role-heading">Post Docs</h2><ul class="profile-list">' + card.replace('Ada Able', 'Stu Dent') + '</ul></div>'
    rows = F.brown_cs_faculty(html)
    assert len(rows) == 1
    assert rank_of(rows[0]['titles']) == 'emeritus'
    assert quote_of('Emeritus Ada Able Professor of Computer Science', rows[0])
    assert 'Room' not in json.dumps(rows)


def test_brown_people_does_not_turn_students_and_staff_into_faculty():
    card = '<li class="people_item"><h3 class="people_item_name"><a href="/a">Ada Able</a></h3><div class="people_item_title">{}</div></li>'
    rows = F.brown_people_faculty(card.format('Professor of Applied Mathematics') + card.format('Graduate Student') + card.format('Business Manager'))
    assert len(rows) == 1


def test_named_faculty_director_retains_membership_without_inventing_professor():
    card = '<h2>Faculty</h2><div class="person-card__info-container"><a class="name" href="/a">Bill Rand</a><p class="title">Goodnight Executive Director</p></div>'
    row = F.ncsu_faculty_cards(card)[0]
    assert row['titles'] == ['Goodnight Executive Director', 'Faculty']
    assert rank_of(row['titles']) == 'other'
    assert quote_of('Faculty Bill Rand Goodnight Executive Director', row)


def test_brown_research_faculty_keeps_source_stated_membership():
    html = '<h2>Research Faculty</h2><li class="people_item"><h3 class="people_item_name"><a href="/a">Ada Able</a></h3><div class="people_item_title">Research Associate</div></li>'
    row = F.brown_people_faculty(html)[0]
    assert row['titles'] == ['Research Associate', 'Research Faculty']
    assert rank_of(row['titles']) == 'research'


def test_cispa_only_faculty_section_and_no_invented_professor_rank():
    card = '<div class="contact-body"><a class="contact-contact" href="/a"><h3 class="contact-title">Ada Able</h3></a></div>'
    html = '<div class="people-headline"><h3>Faculty</h3></div><div>' + card + '</div><div class="people-headline"><h3>Postdoc</h3></div><div>' + card.replace('Ada Able', 'Stu Dent') + '</div>'
    rows = F.cispa_faculty_section(html)
    assert len(rows) == 1
    assert rows[0]['titles'] == ['Faculty']
    assert rank_of(rows[0]['titles']) == 'other'
    assert quote_of('Faculty Ada Able Postdoc Stu Dent', rows[0]) == 'Ada Able [...] Faculty'
    leader = '<div class="people-headline"><h3>Senior Researcher &amp; Research Group Leader</h3></div><div>' + card.replace('Ada Able', 'Research Leader') + '</div>'
    rows = F.cispa_faculty_section(html + leader)
    assert len(rows) == 2
    assert rows[-1]['titles'] == ['Senior Researcher & Research Group Leader']


def test_polyu_preserves_source_name_and_role_without_degrees_or_contacts():
    html = '<div class="ppl-detail-blk__main"><a href="/a"><span class="ppl-detail-blk__name">Prof. LI Qing</span><p class="ppl-detail-blk__title">Chair Professor</p></a><p>BSc; PhD; Phone 123</p></div>'
    row = F.polyu_academic_cards(html)[0]
    assert row['name_listed'] == 'LI Qing'
    assert quote_of('Prof. LI Qing Chair Professor BSc; PhD; Phone 123', row) == 'Prof. LI Qing Chair Professor'
    assert 'Phone' not in json.dumps(row)

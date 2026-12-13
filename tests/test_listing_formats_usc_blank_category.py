"""The2016 USC original prints a faculty appointment with no category value."""
import listing_formats as F


def card(name, category, title):
    return f'''<li class="views-row"><h2 class="title"><a href="/people/person">{name}</a></h2>
    <div class="field-pfl-title">{title}</div><div class="field-pfl-type">{category}</div></li>'''


def test_blank_category_preserves_explicit_joint_professor_appointment():
    title = 'Associate Professor of Data Sciences and Operations, Joint Appointment'
    rows = F.usc_cs_people_views(card('Nazerzadeh, Hamid', '', title))
    assert len(rows) == 1
    assert rows[0]['name_listed'] == 'Nazerzadeh, Hamid'
    assert rows[0]['titles'] == [title]
    assert rows[0]['division'] == ''


def test_blank_category_does_not_supply_a_role():
    assert F.usc_cs_people_views(card('Person, Example', '', 'Research Assistant')) == []
    assert F.usc_cs_people_views(card('Person, Example', '', '')) == []


def test_explicit_nonfaculty_category_is_not_overridden():
    assert F.usc_cs_people_views(card('Person, Example', 'PhD Student', 'Professor in another institution')) == []
    rows = F.usc_cs_people_views(card('Person, Example', 'Research Faculty', 'Research Scientist'))
    assert rows[0]['titles'] == ['Research Scientist']

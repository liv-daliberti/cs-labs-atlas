import listing_formats as F
import listing_rows as R


def card(name, role, category='cat15', unit='cs'):
    return ('<div class="item person ' + category + ' cs" data-unit="' + unit + '"><div class="details">'
            '<div class="name"><a href="/about/people/all-faculty/person">' + name + '</a></div>'
            '<div class="pronouns">they/them</div><div class="title">' + role + '</div>'
            '<div class="contact">contact@example.edu</div></div></div>')


def directory(cards, heading='All Faculty'):
    return '<section><h2>' + heading + '</h2><div class="directory-list">' + cards + '</div></section>'


def test_static_directory_reads_own_literal_roles_without_category_id_inferences():
    html = directory(card('Tarek Abdelzaher', 'Sohaib and Sara Abbasi Professor')
                     + card('Faculty Affiliate', 'Professor, Electrical and Computer Engineering', 'cat43'))
    fmt, entries = F.parse(html)
    assert fmt == 'uiuc_all_faculty_cards'
    assert entries[0]['quote_parts'] == ['Tarek Abdelzaher', 'Sohaib and Sara Abbasi Professor']
    assert entries[1]['titles'] == ['Professor, Electrical and Computer Engineering']
    assert entries[1]['division'] is None
    assert 'they/them' not in str(entries) and 'contact@example.edu' not in str(entries)


def test_announced_hire_retains_the_full_source_quote_and_literal_start_note():
    role = 'Assistant Professor (starting August 2024)'
    entry = F.uiuc_all_faculty_cards(directory(card('Future Faculty', role)))[0]
    assert entry['titles'] == ['Assistant Professor']
    assert entry['appointment_note'] == 'starting August 2024'
    assert entry['quote_parts'] == ['Future Faculty', role]
    assert R.listing_rank(entry['titles'], entry['titles'], appointment_note=entry['appointment_note'], observed_year=2023) == 'other'
    assert R.listing_rank(entry['titles'], entry['titles'], appointment_note=entry['appointment_note'], observed_year=2024) == 'ladder'


def test_missing_role_keeps_the_listed_member_without_borrowing_a_neighbour_title():
    entries = F.uiuc_all_faculty_cards(directory(card('First Faculty', 'Professor') + card('Second Faculty', '')))
    assert entries[1]['titles'] == [] and entries[1]['quote_parts'] == ['Second Faculty']
    assert R.listing_rank(entries[1]['titles'], entries[1]['titles']) == 'other'


def test_nonfaculty_sections_and_explicit_other_unit_cards_are_excluded():
    html = directory(card('Staff Member', 'Professor'), 'Staff')
    html += directory(card('Other Unit', 'Professor', unit='ece'))
    assert F.uiuc_all_faculty_cards(html) == []


def test_older_cards_without_unit_metadata_require_the_literal_uiuc_cs_page_title():
    html = directory(card('Legacy Faculty', 'Professor').replace(' data-unit="cs"', ''))
    cs_page = '<title>All Faculty | Computer Science | UIUC</title>' + html
    assert F.uiuc_all_faculty_cards(cs_page)[0]['name_listed'] == 'Legacy Faculty'
    other_page = '<title>All Faculty | Mathematics | UIUC</title>' + html
    assert F.uiuc_all_faculty_cards(other_page) == []

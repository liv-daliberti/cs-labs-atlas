"""Literal roles stay with their own faculty row, without contact tails."""
import pytest

import listing_formats as F
import listing_rows as R


def quote(html, row):
    flat = ' '.join(' '.join(t for _, t in R.html_extract.blocks(html.encode(), 'text/html', 'https://u.edu/')).split())
    return R.quote_of(flat, row, html)


def mit_card(role):
    return ('<ul class="faculty-list"><li class="views-row"><div class="views-field-title">'
            '<div class="card-title"><a href="person">Ada Able</a></div></div>'
            '<div class="views-field-field-person-title"><div class="field-content">' + role + '</div></div>'
            '<div>contact@example.edu</div></li></ul>')


@pytest.mark.parametrize('encoded,printed', [
    ('Professor of Health Sciences &Technology; EECS Education Officer', 'Professor of Health Sciences &Technology; EECS Education Officer'),
    ('Professor of Health Sciences &amp;Technology EECS Education Officer', 'Professor of Health Sciences &Technology EECS Education Officer'),
    ('Professor &amp; Faculty Officer', 'Professor & Faculty Officer'),
])
def test_mit_retains_literal_unknown_entity_punctuation(encoded, printed):
    html = mit_card(encoded)
    row, = F.mit_eecs_legacy_faculty(html)
    assert row['titles'] == [printed]
    assert quote(html, row) == 'Ada Able [...] ' + printed


def test_mit_omits_contacts_and_keeps_independent_cards():
    html = mit_card('Professor') + mit_card('Lecturer').replace('Ada Able', 'Bob Baker')
    rows = F.mit_eecs_legacy_faculty(html)
    assert [quote(html, row) for row in rows] == ['Ada Able [...] Professor', 'Bob Baker [...] Lecturer']


def test_mit_modern_inline_annotation_does_not_add_a_space_before_comma():
    html = ('<div class="facetwp-template"><div class="people-entry"><h5><a href="person">Ada Able</a></h5>'
            '<p>RSA Professor <span>(Post-Tenure)</span>, [CS]</p></div></div>')
    row, = F.mit_eecs_faculty_cards(html)
    assert row['titles'] == ['RSA Professor (Post-Tenure), [CS]']
    assert quote(html, row) == 'Ada Able [...] RSA Professor (Post-Tenure), [CS]'


def test_csail_raw_name_spacing_is_retained_but_printed_quote_is_collapsed():
    html = ('<div class="info-block"><a href="person"><h2 class="card-heading">Arvind  Satyanarayan</h2></a>'
            '<div class="field--name-field-title">Assistant Professor</div></div>')
    row, = F.mit_csail_pi(html)
    assert row['name_listed'] == 'Arvind  Satyanarayan'
    assert row['quote_name'] == 'Arvind Satyanarayan'
    assert quote(html, row) == 'Arvind Satyanarayan [...] Assistant Professor'


def test_berkeley_quotes_own_role_cell_without_contact_columns():
    html = ('<table class="eecs-static-table"><tbody><tr><td><a href="person">Able, Ada</a></td>'
            '<td>Office</td><td>Phone</td><td>contact@example.edu</td><td>Faculty</td><td>EE</td><td>details</td></tr>'
            '<tr><td>Other, Person</td><td></td><td></td><td></td><td>Staff</td><td>EE</td><td></td></tr></tbody></table>')
    row, = F.berkeley_eecs_directory(html)
    assert quote(html, row) == 'Able, Ada [...] Faculty'
    assert row['titles'] == ['Faculty']


def test_chicago_role_and_name_are_bound_to_the_same_card():
    html = ('<nav>Ada Able Professor</nav><div class="card card--person"><h3 class="card__title">Ada Able</h3>'
            '<div>contact@example.edu</div><div class="card__position">Assistant Professor, Department of Computer Science</div>'
            '<a class="card__url" href="ada">Ada profile</a></div>'
            '<div class="card card--person"><h3 class="card__title">Bob Baker</h3><div class="card__position">Lecturer</div></div>')
    rows = F.uc_card(html)
    assert quote(html, rows[0]) == 'Ada Able [...] Assistant Professor, Department of Computer Science'
    assert quote(html, rows[1]) == 'Bob Baker [...] Lecturer'


def test_chicago_missing_role_does_not_borrow_from_next_card():
    html = ('<div class="card card--person"><h3 class="card__title">Ada Able</h3></div>'
            '<div class="card card--person"><h3 class="card__title">Bob Baker</h3><div class="card__position">Professor</div></div>')
    rows = F.uc_card(html)
    assert rows[0]['titles'] == [] and quote(html, rows[0]) == 'Ada Able'


def test_chicago_last_card_does_not_borrow_a_footer_role_or_profile():
    html = ('<div class="card card--person"><h3 class="card__title">Ada Able</h3></div>'
            '<footer><div class="card__position">Professor</div><a class="card__url" href="unrelated">Elsewhere</a></footer>')
    row, = F.uc_card(html)
    assert row['titles'] == [] and row['profile'] is None
    assert quote(html, row) == 'Ada Able'

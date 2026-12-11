import zlib

import listing_formats as F
import listing_rows as R


def flat(html):
    return R.archived_source_text(zlib.compress(html.encode()), 'text/html')[1]


def test_cornell_role_fragments_quote_their_own_card_and_omit_contact_and_degree():
    html = ('<div class="person-listing"><h6>First Person</h6>'
            '<strong class="inline-field">Assistant Professor</strong>'
            '<span class="inline-field">; Computer Science, Field Member</span>'
            '<span class="inline-field">; Ph.D., Another University, 2014</span>'
            '<p>private@example.edu</p>'
            '<div class="person-listing"><h6>Second Person</h6>'
            '<strong class="inline-field">Professor Emeritus</strong></div></div>')
    first, second = F.cornell_cis_directory(html)
    assert first['titles'] == ['Assistant Professor', 'Computer Science, Field Member']
    assert second['titles'] == ['Professor Emeritus']
    assert R.quote_of(flat(html), first) == 'First Person [...] Assistant Professor [...] Computer Science, Field Member'
    assert 'Professor Emeritus' not in str(first)
    assert 'Ph.D.' not in str(first) and 'private@' not in str(first)
    assert R.quote_of(flat(html).replace('Computer Science, Field Member', ''), first) is None


def test_cornell_legacy_title_binds_beyond_the_name_paragraph_boundary():
    html = ('<div class="person"><div class="info"><h2>Ada Example</h2>'
            '<p>Associate Professor<br>Computer Science<br>Ph.D., Somewhere<br>Research: algorithms</p></div></div>')
    row, = F.cornell_cs_legacy(html)
    assert R.quote_of(flat(html), row) == 'Ada Example [...] Associate Professor [...] Computer Science'


def test_edinburgh_category_is_a_printed_heading_and_never_an_individual_rank():
    html = ('<h2>Academic</h2><div class="inf-people"><ul>'
            '<li><a href="/someone">A. Example</a></li></ul></div>')
    row, = F.edinburgh_inf_people_list(html)
    assert row['titles'] == ['Academic'] and R.rank_of(row['titles']) == 'other'
    assert R.quote_of(flat(html), row) == 'A. Example [...] Academic'
    row, = F.edinburgh_inf_people_list(html.replace('<h2>Academic</h2>', '<h2>Administrative</h2>'))
    assert row['titles'] == [] and row['division'] is None
    assert R.quote_of(flat(html), row) == 'A. Example'

"""Printed TAU roster status must not become part of a person's name."""
import listing_formats as F
import listing_rows as R


def test_researcher_tiles_preserve_printed_status_and_name():
    page = '''<a href="/profile/aaro"><div class="tau-overlay-image-desc">Prof. Jonathan Aaronson<br>Emeritus</div></a>
    <a href="/profile/c35"><div class="tau-overlay-image-desc">Prof. Flavian Abramovici Late<br>Emeritus</div></a>
    <a href="/profile/ret"><div class="tau-overlay-image-desc">Prof. Example Person<br>Retired</div></a>
    <a href="/profile/felix"><div class="tau-overlay-image-desc"><span>Prof.</span> Felix Abramovich<br></div></a>'''
    rows = F.tau_researcher_tiles(page)
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Jonathan Aaronson', ['Prof.', 'Emeritus']),
        ('Flavian Abramovici', ['Prof.', 'Late', 'Emeritus']),
        ('Example Person', ['Prof.', 'Retired']),
        ('Felix Abramovich', ['Prof.']),
    ]
    assert rows[0]['quote_parts'] == ['Prof. Jonathan Aaronson Emeritus']
    assert rows[1]['quote_parts'] == ['Prof. Flavian Abramovici Late Emeritus']
    assert R.rank_of(rows[0]['titles']) == 'emeritus'


def test_researcher_tiles_do_not_invent_an_unprinted_rank():
    page = '<div class="tau-overlay-image-desc">Michael Chapman</div>'
    assert F.tau_researcher_tiles(page) == []

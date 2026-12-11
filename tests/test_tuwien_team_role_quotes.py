from bs4 import BeautifulSoup

import listing_formats as F
import listing_rows as R


def test_tiss_preceding_roles_are_quoted_from_their_own_person_headers():
    html = '''<main><h2>Scientific Staff</h2>
    <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Ao.Univ.Prof. Dipl.-Ing. Dr.techn.</span>
    <span class="wpName"><strong>Karl Grill</strong></span></h3>
    <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Assistant Professor</span>
    <span class="wpName"><strong>Another Person</strong></span></h3>
    <h2>Former Staff</h2>
    <h3 class="wpTissPersonNameHeader"><span class="wpTitle">Univ.Prof.</span>
    <span class="wpName"><strong>Former Person</strong></span></h3></main>'''
    entries = F.tuwien_wp_team(html)
    assert [e['name_listed'] for e in entries] == ['Karl Grill', 'Another Person']
    flat = ' '.join(BeautifulSoup(html, 'html.parser').get_text(' ', strip=True).split())
    assert entries[0]['quote_parts'] == ['Karl Grill', 'Ao.Univ.Prof. Dipl.-Ing. Dr.techn.']
    assert R.quote_of(flat, entries[0]) == 'Karl Grill [...] Ao.Univ.Prof. Dipl.-Ing. Dr.techn.'
    assert entries[1]['quote_parts'] == ['Another Person', 'Assistant Professor']

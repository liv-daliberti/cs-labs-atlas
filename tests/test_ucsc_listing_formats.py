import importlib.util
from pathlib import Path

_TOOLS = Path(__file__).resolve().parents[1] / 'tools'
_spec = importlib.util.spec_from_file_location('listing_formats_ucsc_test', _TOOLS / 'listing_formats.py')
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

CONTACT7 = '<li><noscript><a href="/people/x/contact" rel="nofollow">E-Mail X</a></noscript><script type="text/javascript">document.write(Base64.decode(\'cGVyc29u\'));</script></li>'

# Excerpts of stored Wayback captures of soe.ucsc.edu/departments/computer-science/people/faculty (2016-12-13) and
# soe.ucsc.edu/departments/computer-science-engineering/people/faculty (2019-07-20); e-mail and phone replaced or dropped.
DRUPAL7_2016 = '''<ul id="soe-people-directory-list">
<li class="soe-people-directory-list-letter"><h2><a name="A"></a>A</h2></li>
<li>
<a href="/people/abadi" title="Martin Abadi"><img src="/people/abadi/photo/0" alt="Martin Abadi"></a>
<h3><a href="/people/abadi">Martin Abadi</a></h3>
<ul>CONTACT</ul>
<ul>
<li>Professor Emeritus, Computer Science</li>
</ul>
<ul>
<li>Computer and network security, principles of programming languages</li>
</ul>
<br class="clear">
</li>
<li>
<h3><a href="/people/dustinadams">Dustin Wayne Adams</a></h3>
<ul>CONTACT</ul>
<ul>
<li>000-000-0000</li>
</ul>
<ul>
<li>Engineering 2, Room 249B</li>
</ul>
<br class="clear">
</li>
<li>
<a href="/people/optas"><img src="/people/optas/photo/0" alt="Dimitris Achlioptas"></a>
<h3><a href="/people/optas">Dimitris Achlioptas</a></h3>
<ul>CONTACT</ul>
<ul>
<li>Professor, Computer Science</li>
</ul>
<ul>
<li>000-000-0000</li>
</ul>
<br class="clear">
</li>
</ul>'''.replace('CONTACT', CONTACT7)

DRUPAL8_2022 = '''<ul id="soe-people-directory-list">
<li>
<a href="/people/sbrandt"><img src="/people/sbrandt/photo/0" alt="Scott Brandt"></a>
<h3><a href="/people/sbrandt">Scott Brandt</a></h3>
<ul>
<li><a href="mailto:person@ucsc.edu">person@ucsc.edu</a></li>
</ul>
<ul>
<li>Vice Chancellor for Research</li>
<li>Professor, Computer Science and Engineering</li>
</ul>
<ul>
<li>Kerr Hall</li>
</ul>
<br class="clear">
</li>
<li>
<h3><a href="/people/ninab">Nina T. Bhatti</a></h3>
<ul>
<li><a href="mailto:person@ucsc.edu">person@ucsc.edu</a></li>
</ul>
<ul>
<li>E2-247B</li>
</ul>
<br class="clear">
</li>
</ul>'''

SCHOOLWIDE_2020 = '''<ul id="soe-people-directory-list">
<li><h3><a href="/people/a">Ada A</a></h3><ul><li>x</li></ul><ul><li>Assistant Professor, Electrical and Computer Engineering</li></ul></li>
<li><h3><a href="/people/b">Bo B</a></h3><ul><li>x</li></ul><ul><li>Professor, Computer Science and Engineering</li></ul></li>
<li><h3><a href="/people/c">Cy C</a></h3><ul><li>x</li></ul><ul><li>Professor, Technology Management</li></ul></li>
<li><h3><a href="/people/d">Di D</a></h3><ul><li>x</li></ul><ul><li>Professor, Computer Engineering</li></ul></li>
</ul>'''

# Excerpt of the stored 2026-04-16 capture of engineering.ucsc.edu/departments/computer-science-and-engineering/people/.
CARDS_2026 = '''<h2 class="wp-block-heading" id="leadership">Department Leadership and Advisors</h2>
<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><a class="u-url" href="https://campusdirectory.ucsc.edu/cd_detail?uid=luca"><span class="p-name">Luca de Alfaro</span></a></h3>
<ul class="item-info list-renderer"><li><strong>Title</strong><ul class="inline-list"><li>Professor</li></ul></li></ul></div></div>
<h2 class="wp-block-heading" id="faculty"><strong>Faculty</strong></h2>
<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><a class="u-url" href="https://campusdirectory.ucsc.edu/cd_detail?uid=abadi"><span class="p-name">Martin Abadi</span></a></h3>
<ul class="item-info list-renderer"><li><strong>Title</strong><ul class="inline-list"><li>Professor Emeritus</li></ul></li><li><strong>Campus Email</strong><ul class="inline-list"><li><span><a class="u-email kwa" href="mailto:person@ucsc.edu">person@ucsc.edu</a></span></li></ul></li></ul></div></div>
<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><a class="u-url" href="https://campusdirectory.ucsc.edu/cd_detail?uid=palvaro"><span class="p-name">Peter Alvaro</span></a></h3>
<ul class="item-info list-renderer"><li><strong>Title</strong><ul class="inline-list"><li>Associate Professor</li></ul></li></ul></div></div>
<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><span class="p-name">No Title</span></h3>
<ul class="item-info list-renderer"><li><strong>Campus Email</strong></li></ul></div></div>
</body></html>'''


def test_drupal7_directory_keeps_titles_not_contact():
    e = F.ucsc_cse_any(DRUPAL7_2016)
    assert [x['name_listed'] for x in e] == ['Martin Abadi', 'Dimitris Achlioptas']
    assert e[0]['titles'] == ['Professor Emeritus, Computer Science']
    assert e[0]['profile'] == '/people/abadi'
    assert all('@' not in ' '.join(x['quote_parts']) and '000' not in ' '.join(x['quote_parts']) for x in e)
    assert not F.is_paged(DRUPAL7_2016)


def test_drupal8_multiple_titles_and_untitled_staff():
    e = F.ucsc_cse_any(DRUPAL8_2022)
    assert len(e) == 1 and e[0]['name_listed'] == 'Scott Brandt'
    assert e[0]['titles'] == ['Vice Chancellor for Research', 'Professor, Computer Science and Engineering']


def test_schoolwide_filter_drops_other_departments():
    names = [x['name_listed'] for x in F.ucsc_soe_schoolwide_cse(SCHOOLWIDE_2020)]
    assert names == ['Bo B', 'Di D']


def test_wordpress_cards_only_after_faculty_heading():
    e = F.ucsc_cse_any(CARDS_2026)
    assert [(x['name_listed'], x['titles']) for x in e] == [('Martin Abadi', ['Professor Emeritus']), ('Peter Alvaro', ['Associate Professor'])]
    assert 'ucsc_cse_any' in F.FORMATS and 'ucsc_soe_schoolwide_cse' in F.FORMATS


def test_cards_cut_before_the_end_of_the_page_are_not_a_roster():
    assert F.ucsc_cse_any(CARDS_2026.replace('</body></html>', '')) == []


# Shape of the stored 2023-03-25 capture of engineering.ucsc.edu/.../computer-science-and-engineering/people/ (cut at 1 MiB by the archive: no closing tags, the
# last card split mid-field); e-mail rows dropped.
def _card(name, title):
    return ('<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><a class="u-url" href="https://campusdirectory.ucsc.edu/cd_detail?uid=x">'
            f'<span class="p-name">{name}</span></a></h3><ul class="item-info list-renderer"><li><strong>Title</strong><ul class="inline-list"><li>{title}</li></ul></li></ul></div></div>')


CARDS_CUT_2023 = ('<html><body><h2 id="faculty"><strong>Faculty</strong></h2>' + _card('Martin Abadi', 'Professor Emeritus') + _card('Peter Alvaro', 'Associate Professor')
                  + '<div class="section-item h-card wrap"><div class="item-body"><h3 class="item-name"><a class="u-url" href="https://campus')


def test_truncated_cards_are_a_partial_roster_only_in_the_truncated_format():
    assert F.ucsc_cse_any(CARDS_CUT_2023) == []
    e = F.ucsc_baskin_cards_truncated(CARDS_CUT_2023)
    assert [(x['name_listed'], x['titles']) for x in e] == [('Martin Abadi', ['Professor Emeritus']), ('Peter Alvaro', ['Associate Professor'])]
    assert 'ucsc_baskin_cards_truncated' in F.FORMATS
    whole = CARDS_CUT_2023 + '</div></body></html>'
    assert len(F.ucsc_baskin_cards_truncated(whole)) == len(F.ucsc_baskin_cards(whole))

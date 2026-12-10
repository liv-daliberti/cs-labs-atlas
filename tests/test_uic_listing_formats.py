import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

# Fixtures are article.profile-teaser blocks cut from stored Wayback captures of cs.uic.edu/faculty-staff/faculty/ (2019-07-18, 2022-05-22, 2025-07-08);
# the photo and phone/e-mail blocks are removed. The full captures parse to 54, 63 and 86 entries (one page, no pager).

CS_2019 = '''<div class="directory-list list--flat"><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/john-bell/"> Bell, John </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Lecturer </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/gonzalo-bello/"> Bello, Gonzalo </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Clinical Assistant Professor </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article></div>'''

CS_2022 = '''<div class="directory-list list--flat"><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/asudeh-abolfazl/"> Asudeh, Abolfazl </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Assistant Professor </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/john-bell/"> Bell, John </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Senior Lecturer </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/gonzalo-bello/"> Bello, Gonzalo </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Clinical Assistant Professor </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article></div>'''

CS_2025 = '''<div class="directory-list list--flat"><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/asudeh/"> Asudeh, Abolfazl </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Assistant Professor </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article><article class="profile-teaser"> <div class="_colB"> <h3 class="_title"> <span class="_name"> <a href="https://cs.uic.edu/profiles/ayala-daniel/"> Ayala, Daniel </a> </span> <span class="pipe">|</span> <span class="_academic-title"> Clinical Assistant Professor </span> </h3> <div class="_department"> Department of Computer Science </div> </div> </article></div>'''


def pairs(rows):
    return [(r['name_listed'], r['titles'], r['division']) for r in rows]


def test_2019_teasers_parse_last_first_names_and_titles():
    rows = F.uic_cs_profile_teaser(CS_2019)
    assert pairs(rows) == [('John Bell', ['Lecturer'], 'Department of Computer Science'),
                           ('Gonzalo Bello', ['Clinical Assistant Professor'], 'Department of Computer Science')]
    assert rows[0]['quote_name'] == 'Bell, John'
    assert not F.is_paged(CS_2019)


def test_2022_teasers_keep_the_pages_own_title_words():
    rows = F.uic_cs_profile_teaser(CS_2022)
    assert pairs(rows)[:2] == [('Abolfazl Asudeh', ['Assistant Professor'], 'Department of Computer Science'),
                               ('John Bell', ['Senior Lecturer'], 'Department of Computer Science')]
    assert not F.is_paged(CS_2022)


def test_2025_teasers_and_registration():
    rows = F.uic_cs_profile_teaser(CS_2025)
    assert [r['name_listed'] for r in rows] == ['Abolfazl Asudeh', 'Daniel Ayala']
    assert F.FORMATS['uic_cs_profile_teaser'][0] is F.uic_cs_profile_teaser
    assert F.FORMATS['uic_cs_profile_teaser'][1].search(CS_2025)
    assert not F.is_paged(CS_2025)
    assert 'mailto' not in str(rows) and 'tel:' not in str(rows)


# Fixture cut from the stored Wayback capture of catalog.uic.edu/ucat/the-university/faculty/ (2016-12-14), the Department of Computer Science section (full page: 36 names).
CATALOG_2016 = '''<h3>Department of Engineering Example</h3><p><strong>Someone Else</strong> PhD, Elsewhere<br/></p><h3>Department of Computer Science</h3>
<p><strong>John Bell</strong> PhD, University of Wisconsin<br/>
<strong>Tanya Berger-Wolf</strong> PhD, University of Illinois at Urbana-Champaign<br/>
<strong>Ugo A. Buy</strong> PhD, University of Massachusetts</p><h3>Department of Electrical</h3><p><strong>Not Counted</strong> PhD, Nowhere</p>'''


def test_catalog_faculty_reads_only_the_cs_section_names_and_degrees():
    rows = F.uic_catalog_faculty_cs(CATALOG_2016)
    assert [r['name_listed'] for r in rows] == ['John Bell', 'Tanya Berger-Wolf', 'Ugo A. Buy']
    assert rows[0]['quote_parts'] == ['John Bell', 'PhD, University of Wisconsin']
    assert rows[0]['titles'] == [] and rows[0]['division'] == 'Department of Computer Science'
    assert not F.is_paged(CATALOG_2016)
    assert F.FORMATS['uic_catalog_faculty_cs'][1].search(CATALOG_2016)

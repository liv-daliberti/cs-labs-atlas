"""UMN listing formats. Fixtures are entries cut from real stored Wayback captures (contact, office, photo and script lines removed):
www.cs.umn.edu/people/faculty (20160309, 20200509), www.d.umn.edu/cs/faculty.html (20160608), .../faculty/index.html (20170318),
scse.d.umn.edu/.../computer-science-department/faculty-staff (20170713, 20200616), cse.umn.edu/cs/faculty-directory (20210510),
cse.umn.edu/cs/faculty (20211016), cse.umn.edu/cs/faculty-instructor-directory (20240613), scse.d.umn.edu/.../faculty (20240602)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

D7_2016 = ('<div class="panel-pane pane-views"><h2 class="pane-title">Tenured and Tenure Track Faculty</h2><div class="view-content"><table class="views-view-grid cols-2"><tbody><tr>'
           '<td class="noborder noheader"><div class="views-field views-field-title"><strong class="field-content">Maria Gini</strong></div>'
           '<div class="views-field views-field-field-umn-experts-url"><div class="field-content"><a href="http://experts.umn.edu/en/persons/maria-l-gini">UMN Experts page</a></div></div>'
           '<div class="views-field views-field-field-quick-links-links"><div class="field-content"><a href="http://www-users.cs.umn.edu/~gini">Homepage</a></div></div></td>'
           '<td class="noborder noheader"><div class="views-field views-field-title"><strong class="field-content">Stephen Guy</strong></div></td></tr></tbody></table></div></div>'
           '<div class="panel-pane pane-views"><h2 class="pane-title">Instructors</h2><div class="view view-instructors view-id-instructors"><table class="views-view-grid cols-2"><tbody><tr>'
           '<td class="noborder noheader"><div class="views-field views-field-title"><strong class="field-content">Phillip Barry</strong></div>'
           '<div class="views-field views-field-field-quick-links-links"><div class="field-content"><a href="http://www-users.cs.umn.edu/~barry">Homepage</a></div></div></td></tr></tbody></table></div></div>'
           '<div class="panel-pane pane-views"><h2 class="pane-title">In Memoriam</h2><table><tbody><tr><td class="noborder noheader"><div class="views-field views-field-title"><strong class="field-content">Test Memoriam</strong></div></td></tr></tbody></table></div>')

D7_2020 = ('<div class="panel-pane pane-views pane-tenure-faculty"><h2 class="pane-title"> Tenured and Tenure Track Faculty </h2><div class="view view-tenure-faculty"><table class="views-view-grid cols-2"><tbody><tr>'
           '<td class="noborder noheader"><div class="views-field views-field-title"> <strong class="field-content"><a href="/people/arindam-banerjee">Arindam Banerjee</a></strong> </div>'
           '<div class="views-field views-field-field-quick-links-links"> <div class="field-content"><a href="http://www-users.cs.umn.edu/~banerjee">Homepage</a></div> </div> </td>'
           '<td class="noborder noheader"><div class="views-field views-field-title"> <strong class="field-content"><a href="/people/daniel-boley">Daniel Boley</a></strong> </div></td></tr></tbody></table></div></div>'
           '<div class="panel-pane pane-views"><h2 class="pane-title"> Emeritus Faculty </h2><table><tbody><tr><td class="noborder noheader"><div class="views-field views-field-title"> <strong class="field-content"><a href="/people/frankowski-s-krzysztof">Krzysztof S. Frankowski</a></strong> </div></td></tr></tbody></table></div>')

DULUTH_2016 = ('<div id="maincontent"><h4>Dr. James Allert - Assistant Professor</h4><div class="facultyImage"><img src="/cs/faculty/images/jallert.jpg" class="left" width="90" alt="Dr. James Allert"> </div> '
               '<div class="faculty"> <p>Ed.D., University of Minnesota<br />Research Interests: Programming languages<br /></p> </div><div id="clear"></div><hr />'
               '<h4>Dr. Donald Crouch - Professor Emeritus Retired</h4><div class="facultyImage"></div><div class="faculty"> <p>Ph.D., Southern Methodist University</p> </div><div id="clear"></div><hr />'
               '<h4>Dr. Hudson Turner - Associate Professor &amp; Chair</h4><div class="facultyImage"></div><div class="faculty"> <p>Ph.D., University of Texas at Austin</p> </div><div id="clear"></div></div>')

DULUTH_2017 = ('<div id="maincontent"><h4>Mr. Steve Holtz - Instructor</h4><div class="facultyImage"></div><div class="faculty"> <p>M.Sc., University of Minnesota, Duluth</p> </div><div id="clear"></div></div>')

SCSE_D7 = ('<div class="view-grouping"><div class="views-row views-row-1"><div class="panel-panel-inner"><div class="views-field views-field-title"> <h4 class="field-content fac_staff_list__name"><a href="/computer-science-department/faculty-staff/dr-pete-willemsen-phd">Dr. Pete Willemsen Ph.D.</a></h4> </div>'
           '<div class="views-field views-field-field-professional-title"> <div class="field-content">Professor &amp; Department Head </div> </div></div></div>'
           '<div class="views-row views-row-2"><div class="panel-panel-inner"><div class="views-field views-field-title"> <h4 class="field-content fac_staff_list__name"><a href="/computer-science-department/faculty-staff/dr-james-allert-edd">Dr. James Allert Ed.D</a></h4> </div>'
           '<div class="views-field views-field-field-professional-title"> <div class="field-content">Assistant Professor</div> </div></div></div>'
           '<div class="views-row views-row-3"><div class="panel-panel-inner"><div class="views-field views-field-title"> <h4 class="field-content fac_staff_list__name"><a href="/computer-science-department/faculty-staff/eleazar-leal"> Eleazar Leal</a></h4> </div>'
           '<div class="views-field views-field-field-professional-title"> <div class="field-content"></div> </div></div></div></div>')

SCSE_D10 = ('<div class="view-content"><div class="fac-staff__item views-row"><div class="views-field views-field-title"><h4 class="field-content fac-staff-list__name"><a href="/faculty-staff/pete-willemsen" hreflang="en">Pete Willemsen</a></h4></div>'
            '<div class="views-field views-field-field-professional-title"><div class="field-content">Professor &amp; Department Head </div></div></div>'
            '<div class="fac-staff__item views-row"><div class="views-field views-field-title"><h4 class="field-content fac-staff-list__name"><a href="/faculty-staff/haiyang-wang" hreflang="en">Haiyang Wang</a></h4></div>'
            '<div class="views-field views-field-field-professional-title"><div class="field-content">Associate Professor</div></div></div></div>')

CSE_ENTRIES_2021 = ('<h2 class="widget-title">Faculty</h2><div class="field__items"><div class="field__item"><div class="person-entry-container"><div class="person-info"><div class="person-name"> <a href="/cs/ali-anwar">Ali Anwar</a> </div>'
                    '<div class="field field--name-field-person-job-title field--type-string field--label-hidden field__item">Assistant Professor (Starting January 2022)</div></div></div></div>'
                    '<div class="field__item"><div class="person-entry-container"><div class="person-info"><div class="person-name"> <a href="/cs/daniel-boley">Daniel Boley</a> </div>'
                    '<div class="field field--name-field-person-job-title field--type-string field--label-hidden field__item">Professor, Distinguished University Teaching Professor, Data Science Director of Graduate Studies</div></div></div></div></div>'
                    '<h2 class="widget-title">Retired Faculty</h2><div class="field__items"><div class="field__item"><div class="person-entry-container"><div class="person-info"><div class="person-name">'
                    '<div class="field field--name-field-person-name field--type-string field--label-hidden field__item">Eugene Shragowitz</div></div></div></div></div></div>'
                    '<h2 class="widget-title">In Memoriam</h2><div class="field__items"><div class="field__item"><div class="person-entry-container"><div class="person-info"><div class="person-name"> <a href="https://cse.umn.edu/cs/memoriam-john-carlis">John Carlis</a> </div></div></div></div></div>')

CSE_LISTING_2024 = ('<div class="paragraph--type--content-listing-advanced-"><div class="wrapper "><div class="people-listing people-listing-format-two-col"><div class="view-content">'
                    '<div class="views-row"><div class="pl-col-two"><div class="pl-item people-title"> <a href="/cs/ali-anwar" hreflang="en">Ali Anwar</a> </div><div class="pl-item people-jobroles"> Assistant Professor</div></div></div>'
                    '<div class="views-row"><div class="pl-col-two"><div class="pl-item people-title"> <a href="/cs/phillip-barry" hreflang="en">Phillip Barry</a> </div>'
                    '<div class="pl-item people-jobroles"> Teaching Professor, Associate Department Head of Instruction</div></div></div></div></div></div></div>'
                    '<div class="paragraph--type--content-listing-advanced-"><div class="wrapper "><h2 class="widget-title">Retired Faculty</h2><div class="people-listing people-listing-format-two-col"><div class="view-content">'
                    '<div class="views-row"><div class="pl-col-two"><div class="pl-item people-title"> <a href="/cs/eugene-shragowitz" hreflang="en">Eugene Shragowitz</a> </div></div></div></div></div></div></div>'
                    '<div class="paragraph--type--content-listing-advanced-"><div class="wrapper "><h2 class="widget-title">In Memoriam</h2><div class="people-listing"><div class="view-content">'
                    '<div class="views-row"><div class="pl-col-two"><div class="pl-item people-title"> <a href="/cs/memoriam-x">Test Memoriam</a> </div></div></div></div></div></div></div>')


def _names(rows):
    return [r['name_listed'] for r in rows]


def test_cs_d7_2016_sections_are_titles_and_memoriam_skipped():
    rows = F.umn_cs_d7_faculty(D7_2016)
    assert _names(rows) == ['Maria Gini', 'Stephen Guy', 'Phillip Barry']
    assert [r['titles'] for r in rows] == [['Tenured and Tenure Track Faculty']] * 2 + [['Instructors']]
    assert rows[0]['homepage'] == 'http://www-users.cs.umn.edu/~gini' and rows[0]['profile'] is None
    assert not F.is_paged(D7_2016) and '@' not in str(rows)


def test_cs_d7_2020_profile_links():
    rows = F.umn_cs_d7_faculty(D7_2020)
    assert _names(rows) == ['Arindam Banerjee', 'Daniel Boley', 'Krzysztof S. Frankowski']
    assert rows[0]['profile'] == '/people/arindam-banerjee' and rows[2]['titles'] == ['Emeritus Faculty']
    assert F.parse(D7_2020, 'umn_cs_d7_faculty')[0] == 'umn_cs_d7_faculty'


def test_duluth_legacy_h4_titles_and_honorifics():
    rows = F.umn_duluth_cs_legacy(DULUTH_2016)
    assert _names(rows) == ['James Allert', 'Donald Crouch', 'Hudson Turner']
    assert [r['titles'][0] for r in rows] == ['Assistant Professor', 'Professor Emeritus Retired', 'Associate Professor & Chair']
    assert rows[0]['quote_parts'] == ['Dr. James Allert - Assistant Professor']
    assert _names(F.umn_duluth_cs_legacy(DULUTH_2017)) == ['Steve Holtz']
    assert F.parse(DULUTH_2016)[0] == 'umn_duluth_cs_legacy'


def test_scse_d7_degree_suffix_dropped_and_titleless_kept_names_only():
    rows = F.umn_scse_any(SCSE_D7)
    assert _names(rows) == ['Pete Willemsen', 'James Allert', 'Eleazar Leal']
    assert rows[2]['titles'] == [] and rows[2]['quote_parts'] == ['Eleazar Leal']
    assert rows[0]['quote_name'] == 'Dr. Pete Willemsen Ph.D.' and rows[0]['titles'] == ['Professor & Department Head']
    assert F.parse(SCSE_D7)[0] == 'umn_scse_fac_staff_d7'


def test_scse_d10_cards():
    rows = F.umn_scse_any(SCSE_D10)
    assert _names(rows) == ['Pete Willemsen', 'Haiyang Wang']
    assert rows[1]['titles'] == ['Associate Professor'] and rows[1]['profile'] == '/faculty-staff/haiyang-wang'
    assert not F.is_paged(SCSE_D10) and '@' not in str(rows)


def test_cse_person_entries_2021_sections():
    rows = F.umn_cse_any(CSE_ENTRIES_2021)
    assert _names(rows) == ['Ali Anwar', 'Daniel Boley', 'Eugene Shragowitz']
    assert rows[0]['titles'] == ['Assistant Professor (Starting January 2022)']
    assert rows[2]['titles'] == ['Retired Faculty'] and rows[2]['profile'] is None
    assert F.parse(CSE_ENTRIES_2021, 'umn_cse_any')[0] == 'umn_cse_any'


def test_cse_people_listing_2024():
    rows = F.umn_cse_any(CSE_LISTING_2024)
    assert _names(rows) == ['Ali Anwar', 'Phillip Barry', 'Eugene Shragowitz']
    assert rows[1]['titles'] == ['Teaching Professor, Associate Department Head of Instruction']
    assert rows[2]['titles'] == ['Retired Faculty'] and not F.is_paged(CSE_LISTING_2024)


def test_umn_personal_profile_reads_name_and_title_only():
    spec = importlib.util.spec_from_file_location('profile_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'profile_formats.py'))
    pf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pf)
    # shape of www-users.cs.umn.edu/~boley/ (capture 20180129091720); contact lines removed
    page = ('<html><head><title>Daniel Boley</title></head><body><h1>Daniel Boley</h1><p>Professor</p><p>interests: Numerical Linear Algebra, Data Mining.</p>'
            '<script>var x=1</script></body></html>')
    out = pf.parse(page, 'umn_personal_profile')
    assert out == dict(name_listed='Daniel Boley', titles=['Professor'])
    assert pf.parse('<html><body><h1>Index of /</h1><p>files</p></body></html>', 'umn_personal_profile') is None

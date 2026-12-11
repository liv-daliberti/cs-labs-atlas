"""TAMU CSE profile-feed format: fixtures are entries cut from real stored Wayback captures of engineering.tamu.edu/profile-data.json
(20190324, 20220404, 20250606), with the contact fields (office, phone, e-mail) and image paths removed."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

FEED_2019 = '[{"id": 23, "name": "Tanzir Ahmed", "sortname": "Ahmed", "firstname": "Tanzir", "tag": ["cse", "Faculty"], "link": "/cse/profiles/ahmed-tanzir.html", "titles": ["Instructional Assistant Professor"]}, {"id": 25, "name": "Anxiao (Andrew) Jiang", "sortname": "Jiang", "firstname": "Anxiao (Andrew)", "tag": ["cse", "Faculty"], "link": "/cse/profiles/ajiang.html", "titles": ["Associate Professor"]}, {"id": 29, "name": "Andruid Kerne", "sortname": "Kerne", "firstname": "Andruid", "tag": ["cse", "Faculty"], "link": "/cse/profiles/akerne.html", "titles": ["Professor"]}, {"id": 88, "name": "Bart S. Childs", "sortname": "Childs", "firstname": "Bart S.", "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bchilds.html", "titles": ["Professor Emeritus"]}, {"id": 114, "name": "Bruce H. McCormick (1928 - 2007)", "sortname": "McCormick", "firstname": "Bruce H. ", "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bmccormick.html", "titles": ["Professor Emeritus"]}, {"id": 31, "name": "Ergun Akleman", "sortname": "Akleman", "firstname": "Ergun", "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/akleman-ergun.html", "titles": ["Professor"]}, {"id": 143, "name": "Bronis de Supinski", "sortname": "Supinski", "firstname": "Bronis de", "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/bsupinski.html", "titles": ["Adjunct Associate Professor"]}, {"id": 89, "name": "Blake Dworaczyk", "sortname": "Dworaczyk", "firstname": "Blake", "tag": ["cse", "Staff"], "link": "/cse/profiles/bdworaczyk.html", "titles": ["Senior Information Technology Professional I"]}, {"id": 99, "name": "Andrea Bernal", "sortname": "Bernal", "firstname": "Andrea", "tag": ["cse", "Staff"], "link": "/cse/profiles/bernal-andrea.html", "titles": ["Business Coordinator II"]}, {"id": 0, "name": "Ali Abur", "sortname": "Abur ", "firstname": "Ali", "tag": ["electrical", "Faculty"], "link": "/electrical/profiles/aabur.html", "titles": ["Adjunct Professor"]}]'

FEED_2022 = '[{"id": 28, "name": "Anxiao (Andrew) Jiang", "sortname": "Jiang", "firstname": "Anxiao (Andrew)", "tagSets": [["Affiliated Faculty", "electrical"], ["Faculty", "ce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/ajiang.html", "titles": ["Professor, Computer Science & Engineering"]}, {"id": 33, "name": "Andruid Kerne", "sortname": "Kerne", "firstname": "Andruid", "tagSets": [["Faculty", "ce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/akerne.html", "titles": ["Professor, Computer Science & Engineering"]}, {"id": 34, "name": " Andreas Klappenecker", "sortname": "Klappenecker", "firstname": "Andreas", "tagSets": [["Faculty", "ce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/aklappenecker.html", "titles": ["Professor, Computer Science & Engineering"]}, {"id": 105, "name": "Bart S. Childs", "sortname": "Childs", "firstname": "Bart S.", "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bchilds.html", "titles": ["Professor Emeritus, Computer Science & Engineering"]}, {"id": 136, "name": "Bruce H. McCormick (1928 - 2007)", "sortname": "McCormick", "firstname": "Bruce H. ", "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bmccormick.html", "titles": ["Professor Emeritus, Computer Science & Engineering"]}, {"id": 35, "name": "Ergun Akleman", "sortname": "Akleman", "firstname": "Ergun", "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/akleman-ergun.html", "titles": ["Affiliated Faculty, Computer Science & Engineering", "Professor, College of Architecture, Department of Visualization"]}, {"id": 55, "name": "Flemming Andersen", "sortname": "Andersen", "firstname": "Flemming", "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/andersen-flemming.html", "titles": ["Adjunct Faculty, Computer Science & Engineering", "Professor of Practice"]}, {"id": 117, "name": "Andrea Bernal", "sortname": "Bernal", "firstname": "Andrea", "tag": ["cse", "Staff"], "link": "/cse/profiles/bernal-andrea.html", "titles": ["Business Coordinator II"]}, {"id": 120, "name": "Kimberly Betancourt", "sortname": "Betancourt", "firstname": "Kimberly", "tag": ["cse", "Staff"], "link": "/cse/profiles/betancourt-kimberly.html", "titles": ["Business Coordinator I"]}, {"id": 2, "name": "Amarnath Banerjee", "sortname": "Banerjee", "firstname": "Amarnath", "tag": ["industrial", "Faculty"], "link": "/industrial/profiles/abanerjee.html", "titles": ["Professor, Industrial & Systems Engineering", "Affiliated Faculty, Health Policy and Management, School of Rural Public Health"]}]'

FEED_2025 = '[{"id": 24, "name": "Anxiao &quot;Andrew&quot; Jiang", "sortname": "Jiang", "firstname": "Anxiao \\"Andrew\\"", "tagSets": [["Faculty", "csce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/ajiang.html", "titles": ["Professor, Computer Science & Engineering"]}, {"id": 28, "name": " Andreas Klappenecker", "sortname": "Klappenecker", "firstname": "Andreas", "tagSets": [["Faculty", "csce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/aklappenecker.html", "titles": ["Professor, Computer Science & Engineering"]}, {"id": 87, "name": "Ariful Azad", "sortname": "Azad", "firstname": "Ariful", "tagSets": [["Faculty", "csce"]], "tag": ["cse", "Faculty"], "link": "/cse/profiles/azad-ariful.html", "titles": ["Associate Professor, Computer Science & Engineering"]}, {"id": 112, "name": "Bart S. Childs", "sortname": "Childs", "firstname": "Bart S.", "tagSets": [["Emeritus Faculty", "csce"]], "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bchilds.html", "titles": ["Professor Emeritus, Computer Science & Engineering"]}, {"id": 145, "name": "Bruce H. McCormick (1928 - 2007)", "sortname": "McCormick", "firstname": "Bruce H. ", "tagSets": [["Emeritus Faculty", "csce"]], "tag": ["cse", "Emeritus Faculty"], "link": "/cse/profiles/bmccormick.html", "titles": ["Professor Emeritus, Computer Science & Engineering"]}, {"id": 29, "name": "Ergun Akleman", "sortname": "Akleman", "firstname": "Ergun", "tagSets": [["Affiliated Faculty", "csce"]], "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/akleman-ergun.html", "titles": ["Affiliated Faculty, Computer Science & Engineering", "Professor, Visualization Discipline, School of Performance, Visualization & Fine Arts"]}, {"id": 56, "name": "Flemming Andersen", "sortname": "Andersen", "firstname": "Flemming", "tagSets": [["Affiliated Faculty", "csce"]], "tag": ["cse", "Affiliated Faculty"], "link": "/cse/profiles/andersen-flemming.html", "titles": ["Adjunct Professor of Practice, Computer Science & Engineering"]}, {"id": 61, "name": "Weston Annis", "sortname": "Annis", "firstname": "Weston", "tagSets": [["Staff", "csce"]], "tag": ["cse", "Staff"], "link": "/cse/profiles/annis-weston.html", "titles": ["IT Professional II"]}, {"id": 128, "name": "Andrea Bernal", "sortname": "Bernal", "firstname": "Andrea", "tagSets": [["Staff", "csce"]], "tag": ["cse", "Staff"], "link": "/cse/profiles/bernal-andrea.html", "titles": ["Business Coordinator III"]}, {"id": 1, "name": "Amarnath Banerjee", "sortname": "Banerjee", "firstname": "Amarnath", "tagSets": [["Faculty", "industrial"]], "tag": ["industrial", "Faculty", "Leadership"], "link": "/industrial/profiles/abanerjee.html", "titles": ["Associate Department Head for Undergraduate Affairs, Industrial & Systems Engineering", "Professor, Industrial & Systems Engineering"]}]'


def _check(feed, n_rows, n_faculty):
    rows = F.tamu_cse_profile_feed(feed)
    assert F.parse(feed)[0] == 'tamu_cse_profile_feed'
    assert not F.is_paged(feed)
    assert len(rows) == n_rows
    assert sum(1 for r in rows if r['division'] == 'Faculty') == n_faculty
    assert {r['division'] for r in rows} <= {'Faculty', 'Emeritus Faculty', 'Affiliated Faculty'}
    assert all(r['name_listed'] and r['quote_parts'][0] == r['quote_name'] for r in rows)
    assert '@' not in str(rows) and 'phone' not in str(rows).lower()
    return rows


def test_feed_2019_tag_cse_staff_and_other_departments_dropped():
    rows = _check(FEED_2019, 7, 3)
    assert all(r['titles'] for r in rows)


def test_feed_2022_tag_sets_and_titles():
    rows = _check(FEED_2022, 7, 3)
    assert all(r['titles'] for r in rows)


def test_feed_2025_csce_tag_set_and_html_entities():
    rows = _check(FEED_2025, 7, 3)
    assert all('&' not in r['name_listed'] for r in rows)


def test_non_json_page_is_not_this_format():
    assert F.tamu_cse_profile_feed('<html><body>Faculty</body></html>') == []
    assert F.parse('<html><body>Faculty</body></html>')[0] != 'tamu_cse_profile_feed'


RECORDS_2016 = '<div class="row"><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n              \n            <h4>\n                <a href="/cse/people/namato" title="Nancy M. Amato">Nancy M. Amato</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Unocal Professor, OSIS Director</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n              \n            <h4>\n                <a href="/cse/people/rbettati" title="Riccardo Bettati">Riccardo Bettati</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Professor</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n              \n            <h4>\n                <a href="/cse/people/jcaverlee" title="James Caverlee">James Caverlee</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Associate Professor</h5>\n                </div>\n              \n          </div></div>'

RECORDS_2017 = '<div class="row"><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/namato" title="Nancy M. Amato">Nancy M. Amato</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Unocal Professor, Regents Professor</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/andersen-flemming" title="Flemming Andersen">Flemming Andersen</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Professor of Practice</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/rbettati" title="Riccardo Bettati">Riccardo Bettati</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Professor</h5>\n                </div>\n              \n          </div></div>'

RECORDS_2018 = '<div class="row"><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/ahmed-tanzir" title="Tanzir Ahmed">Tanzir Ahmed</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Instructional Assistant Professor</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/namato" title="Nancy M. Amato">Nancy M. Amato</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Unocal Professor, Regents Professor</h5>\n                </div>\n              \n          </div><div class=\'record medium-6 columns\'>\n\t\t\t<hr />\n               \n            <h4>\n                <a href="/cse/people/andersen-flemming" title="Flemming Andersen">Flemming Andersen</a>\n            </h4>\n                <div class="add-bottom">\n                    <h5>Professor of Practice</h5>\n                </div>\n              \n          </div></div>'


def test_records_2016_2018_names_titles_no_contact():
    for page in (RECORDS_2016, RECORDS_2017, RECORDS_2018):
        rows = F.tamu_cse_people_records(page)
        assert len(rows) == 3 and all(r['division'] == 'Faculty' and r['titles'] for r in rows)
        assert F.parse(page)[0] == 'tamu_cse_people_records'
        assert not F.is_paged(page)
        assert '@' not in str(rows) and 'Phone' not in str(rows) and 'Office' not in str(rows)


def test_any_dispatches_both_eras():
    assert F.tamu_cse_any(RECORDS_2017) == F.tamu_cse_people_records(RECORDS_2017)
    assert F.tamu_cse_any(FEED_2022) == F.tamu_cse_profile_feed(FEED_2022)


def test_feed_entities_kept_in_quote_and_decoded_in_name():
    feed = '[{"name": "Zoran Budimli&#263;", "tag": ["cse", "Faculty"], "link": "/cse/profiles/zb.html", "titles": ["Professor, Eric D. Rubin &#146;06"]}]'
    rows = F.tamu_cse_profile_feed(feed)
    assert rows[0]['name_listed'] == 'Zoran Budimlić'
    assert rows[0]['quote_parts'] == ['Zoran Budimli&#263;', 'Professor, Eric D. Rubin &#146;06']


# Graduate catalog Faculty tab (ladder 3, 2021 gap): entries cut from the real stored Wayback captures of
# catalog.tamu.edu/graduate/colleges-schools-interdisciplinary/engineering/computer-science/ (20210413140005 edition 2020-2021, 20211221215227 edition 2021-2022).
CAT_2021H1 = '<div id="facultycontainer" role="tabpanel" aria-labelledby="facultyinventorytab" class="page_content  tab_content ">\n<div class="keeptogether"><p>Ahmed, Sarker T, Instructional Assistant Professor<br />Computer Science &amp; Engineering<br />PHD, Texas A&amp;M University, 2016<br/>\n</p></div><div class="keeptogether"><p>Akleman, Ergun, Professor<br />Computer Science &amp; Engineering<br />PHD, Georgia Institute of Technology, 1992<br/>\n</p></div><div class="keeptogether"><p>Amato, Nancy M, Professor<br />Computer Science &amp; Engineering<br />PHD, University of Illinois, 1995<br/>\n</p></div><div class="keeptogether"><p>Bettati, Riccardo, Professor<br />Computer Science &amp; Engineering<br />PHD, University of Illinois, 1994<br/>\n</p></div>\n</div>'
CAT_2021H2 = '<div id="facultycontainer" role="tabpanel" aria-labelledby="facultyinventorytab" class="page_content  tab_content ">\n<div class="keeptogether"><p>Ahmed, Sarker T, Instructional Assistant Professor<br />Computer Science &amp; Engineering<br />PHD, Texas A&amp;M University, 2016<br/>\n</p></div><div class="keeptogether"><p>Akleman, Ergun, Professor<br />Computer Science &amp; Engineering<br />PHD, Georgia Institute of Technology, 1992<br/>\n</p></div><div class="keeptogether"><p>Bettati, Riccardo, Professor<br />Computer Science &amp; Engineering<br />PHD, University of Illinois, 1994<br/>\n</p></div><div class="keeptogether"><p>Carlisle, Martin, Professor of the Practice<br />Computer Science &amp; Engineering<br />PHD, Princeton University, 1993<br/>\n</p></div>\n</div>'


def test_catalog_faculty_2021_editions():
    for cap, n in ((CAT_2021H1, 4), (CAT_2021H2, 4)):
        fmt, rows = F.parse(cap, 'tamu_catalog_faculty')
        assert fmt == 'tamu_catalog_faculty' and len(rows) == n
        assert not F.is_paged(cap)
        assert all(r['name_listed'].count(',') >= 1 and r['titles'][0].endswith(' Computer Science & Engineering') for r in rows)
        assert all(r['quote_parts'][0].startswith(r['name_listed'] + ', ') and r['titles'][0] in r['quote_parts'][0] for r in rows)
        assert '@' not in str(rows)
    assert F.tamu_catalog_faculty(CAT_2021H1)[0]['name_listed'] == 'Ahmed, Sarker T'
    assert F.tamu_catalog_faculty(CAT_2021H1)[0]['titles'] == ['Instructional Assistant Professor Computer Science & Engineering']


def test_catalog_faculty_not_a_catalog_page():
    assert F.tamu_catalog_faculty('<html><body>Faculty</body></html>') == []

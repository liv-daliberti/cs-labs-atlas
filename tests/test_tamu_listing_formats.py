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
    assert all(r['name_listed'] and r['quote_parts'][0] == r['name_listed'] for r in rows)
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
    assert '&quot;' not in str(rows) and '&amp;' not in str(rows)


def test_non_json_page_is_not_this_format():
    assert F.tamu_cse_profile_feed('<html><body>Faculty</body></html>') == []
    assert F.parse('<html><body>Faculty</body></html>')[0] != 'tamu_cse_profile_feed'

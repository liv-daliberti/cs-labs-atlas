"""UCLA General Catalog faculty sections -> roster entries (D-0109). Fixtures are verbatim excerpts of the stored 2016-17 and 2019-20 PDFs (pdftotext -raw)."""
import ucla_catalog_listings as UC

CS_2016 = """COMPUTER SCIENCE
Henry Samueli School of Engineering
and Applied Science
UCLA
4732 Boelter Hall
Mario Gerla, PhD, Chair
Professors
Junghoo (John) Cho, PhD
Mario Gerla, PhD (Jonathan B. Postel Professor of
Networking)
D. Stott Parker, Jr., PhD
Professors Emeriti
Leonard Kleinrock, PhD
Senior Lecturers S.O.E.
Leon Levine, MS, Emeritus
Adjunct Professors
Alan C. Kay, PhD
Adjunct Associate Professor
Giovanni Pau, PhD
Scope and Objectives
Computer science is concerned with the de-
"""

ECE_2019 = """ELECTRICAL AND
COMPUTER
ENGINEERING
Henry Samueli School of Engineering and
Applied Science
Faculty Roster
Professors
Asad A. Abidi, PhD
Professors Emeriti
Alan N. Willson, Jr., PhD (Charles P. Reames
Endowed Professor Emeritus of Electrical
Engineering)
Electrical and Computer Engineering / 479
Lecturer PSOE
Mary P
. Greene, MS
Overview
text
"""


def test_cs_section():
    sec = UC.parse_text(CS_2016)['CS']
    got = [(e['name'], e['title']) for e in sec['entries']]
    assert got == [('Junghoo (John) Cho', 'Professor'), ('Mario Gerla', 'Professor'), ('D. Stott Parker, Jr.', 'Professor'),
                   ('Leonard Kleinrock', 'Professor Emeritus'), ('Leon Levine', 'Senior Lecturer S.O.E.'), ('Alan C. Kay', 'Adjunct Professor'),
                   ('Giovanni Pau', 'Adjunct Associate Professor')]
    assert not sec['unread']
    assert sec['entries'][1]['quote'] == 'Mario Gerla, PhD (Jonathan B. Postel Professor of Networking)'
    assert all(e['quote'] in sec['quote'] for e in sec['entries'])


def test_wrapped_heading_titles_and_furniture():
    sec = UC.parse_text(ECE_2019)['ECE']
    assert sec['heading'] == 'ELECTRICAL AND COMPUTER ENGINEERING'
    names = [e['name'] for e in sec['entries']]
    assert names == ['Asad A. Abidi', 'Alan N. Willson, Jr.', 'Mary P. Greene']
    assert sec['entries'][1]['quote'].endswith('Electrical Engineering)')
    assert sec['entries'][2]['title'] == 'Lecturer PSOE'
    assert not sec['unread']


def test_chapter_needs_school_line():
    assert UC.parse_text('COMPUTER SCIENCE\nComputer Science . . . 261\nProfessors\nA B, PhD\nOverview\n') == {}


def test_heading_title():
    assert UC.heading_title('Professors Emeriti') == 'Professor Emeritus'
    assert UC.heading_title('Assistant Professors') == 'Assistant Professor'


# Structure of a stored rendered page (catalog.registrar.ucla.edu/browse/Departments/ComputerScience/Faculty-Roster?siteYear=2023), shortened.
DOM_2023 = (
    '<html><body><div id="viewing-year-message"><div>You\'re now viewing the 2023-24 Catalog</div></div>'
    '<h1>Computer Science Faculty Roster</h1>'
    '<h2 class="faculty">Professors</h2><ul style="list-style-type: none;">'
    '<li>Junghoo (John) Cho, PhD</li>'
    '<li>Jason (Jingsheng) Cong, PhD <em>(Volgenau Professor of Engineering Excellence)</em></li>'
    '<li>Helen Hsu Chan</li><li>Mary P. Greene, MAT</li></ul>'
    '<h2 class="faculty">Professors Emeriti</h2><ul><li>Leonard Kleinrock, PhD</li></ul>'
    '<h2 class="faculty">Adjunct Assistant Professors</h2><ul><li>Carey S. Nachenberg, MS</li></ul>'
    '<script>var x = "Eskin, PhD";</script></body></html>'
)


def test_parse_dom():
    edition, section, entries, unread = UC.parse_dom(DOM_2023)
    assert edition == '2023-24' and not unread
    assert [(e['name'], e['title']) for e in entries] == [
        ('Junghoo (John) Cho', 'Professor'), ('Jason (Jingsheng) Cong', 'Professor'), ('Helen Hsu Chan', 'Professor'), ('Mary P. Greene', 'Professor'),
        ('Leonard Kleinrock', 'Professor Emeritus'), ('Carey S. Nachenberg', 'Adjunct Assistant Professor')]
    assert entries[1]['note'] == '(Volgenau Professor of Engineering Excellence)'
    assert entries[2]['degree'] == ''
    assert all(e['quote'] in section for e in entries) and 'Eskin' not in section


def test_parse_dom_needs_edition_label():
    assert UC.parse_dom(DOM_2023.replace('viewing the 2023-24 Catalog', 'nothing')) is None


def test_js_url():
    assert UC.js_url('CS', 2023).endswith('/ComputerScience/Faculty-Roster?siteYear=2023')
    assert UC.js_url('CS', 2026).endswith('/ComputerScience/Faculty-Roster')
    assert '/Departments/Statistics/Faculty-Roster?siteYear=2022' in UC.js_url('STAT', 2022)
    assert '/StatisticsandDataScience/' in UC.js_url('STAT', 2023)

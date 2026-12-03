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

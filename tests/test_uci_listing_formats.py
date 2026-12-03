"""UC Irvine General Catalogue faculty-list format (excerpts of real stored Wayback captures of catalogue.uci.edu, 2016 and 2020 editions)."""
import re

import listing_formats as F
from listing_rows import quote_of, rank_of

# donaldbrenschoolofinformationandcomputersciences, capture 2016-06-12: only the first entry's div carries class="faculty"
ICS_2016 = """<div id="facultycontainer" class="tab_content">
<div class="clearfix">
<h2>Faculty</h2>
<div class="faculty"><span class="name">Shannon L. Alfaro</span><span class="degree">, M.S. University of California, Irvine, </span> <span class="title"><em>Lecturer</em></span><span class="department"><em> of Computer Science</em></span> </div><div><span class="name">Animashree Anandkumar</span><span class="degree">, Ph.D. Cornell University, </span> <span class="title"><em>Assistant Professor</em></span><span class="department"><em> of Electrical Engineering and Computer Science</em></span><span class="department"><em>; Computer Science</em></span><span class="research"> (statistical inference and learning of graphical models, scalable network algorithms) </span></div></div></div>"""

# the same page, capture 2020-06-03 (all entries classed, entries with several title and department spans)
ICS_2020 = """<div id="facultycontainer" class="tab_content">
<div class="clearfix"><h2>Faculty</h2>
<div class="faculty"><span class="name">Iftekhar Ahmed</span>, <span class="degree">Ph.D. Oregon State University</span>,  <span class="title"><em>Assistant Professor</em></span> <span class="department"><em> of Informatics</em></span> <span class="research"> (data mining, software engineering, software testing and analysis, software maintenance, empirical studies)</span></div><div class="faculty"><span class="name">Jonathan Alexander</span>, <span class="degree">Ph.D. Louisiana State University</span>,  <span class="title"><em>Campus Writing Coordinator and</em></span> <span class="title"><em>Professor</em></span> <span class="department"><em> of English</em></span><span class="department"><em>; Culture and Theory; Education; Gender and Sexuality Studies; Informatics</em></span> <span class="research"> (writing studies, sexuality studies, queer theory, new media studies)</span></div><div class="faculty"><span class="name">Michael Carey</span>, <span class="degree">Ph.D. University of California, Berkeley</span>,  <span class="title"><em>Donald Bren Professor of Information &amp; Computer Sciences and</em></span> <span class="title"><em>Distinguished Professor</em></span> <span class="department"><em> of Computer Science</em></span> <span class="research"> (databases and data mining, parallel and distributed systems)</span></div></div></div>"""

CS_FILTER = re.compile(r'(?<!engineering and )computer science(?!s)', re.I)
EECS_FILTER = re.compile(r'electrical engineering and computer science', re.I)


def _flat(h):
    return ' '.join(re.sub(r'<[^>]+>', ' ', h).replace('&amp;', '&').split())


def test_2016_bare_divs_are_entries_and_departments_are_titles():
    name, rows = F.parse(ICS_2016)
    assert name == 'uci_catalogue_faculty' and [r['name_listed'] for r in rows] == ['Shannon L. Alfaro', 'Animashree Anandkumar']
    assert rows[0]['titles'] == ['Lecturer', 'Computer Science']
    assert rows[1]['titles'] == ['Assistant Professor', 'Electrical Engineering and Computer Science', 'Computer Science']


def test_2020_multiple_spans_and_joint_departments():
    rows = F.uci_catalogue_faculty(ICS_2020)
    assert [r['name_listed'] for r in rows] == ['Iftekhar Ahmed', 'Jonathan Alexander', 'Michael Carey']
    assert rows[1]['titles'] == ['Campus Writing Coordinator and', 'Professor', 'English',
                                 'Culture and Theory; Education; Gender and Sexuality Studies; Informatics']
    assert rows[2]['titles'][-1] == 'Computer Science' and 'research' not in str(rows).lower().replace('researchers', '')


def test_every_entry_has_a_verbatim_quote_and_a_rank():
    for html in (ICS_2016, ICS_2020):
        for r in F.uci_catalogue_faculty(html):
            assert quote_of(_flat(html), r) and rank_of(r['titles']) in ('ladder', 'lecturer')


def test_department_filters_do_not_cross_over():
    rows = {r['name_listed']: r for r in F.uci_catalogue_faculty(ICS_2020)}
    assert not any(CS_FILTER.search(t) for t in rows['Jonathan Alexander']['titles'])
    assert any(re.search('informatics', t, re.I) for t in rows['Jonathan Alexander']['titles'])
    carey = rows['Michael Carey']['titles']   # 'Donald Bren Professor of Information & Computer Sciences' is not Computer Science, the department is
    assert sum(bool(CS_FILTER.search(t)) for t in carey) == 1
    ana = {r['name_listed']: r for r in F.uci_catalogue_faculty(ICS_2016)}['Animashree Anandkumar']['titles']
    assert any(EECS_FILTER.search(t) for t in ana) and sum(bool(CS_FILTER.search(t)) for t in ana) == 1

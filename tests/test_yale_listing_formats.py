"""Fixture tests for the Yale CS listing format (rows cut from real Wayback captures of cpsc.yale.edu/people/faculty; contact lines replaced)."""
import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1] / 'tools' / 'listing_formats.py')
F = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(F)

CPSC_2016 = '<table class="views-table cols-0"><tbody>\n<tr class="odd views-row-first"> <td class="views-field views-field-picture" > <a href="/people/daniel-abadi"></a> </td> <td class="views-field views-field-name" > <a href="/people/daniel-abadi" title="View user profile." class="username">Daniel Abadi</a>, M.Phil Cambridge University Ph.D. M.I.T. Joined Yale Faculty 2007. <br />Associate Professor of Computer Science<br />AKW 201, 51 Prospect St, New Haven, CT 06511-8937<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000<br /><a href="http://cs-www.cs.yale.edu/homes/dna/">Website</a> </td> <td class="views-field views-field-edit-node" > </td> </tr>\n<tr class="odd"> <td class="views-field views-field-picture" > <a href="/people/james-aspnes"></a> </td> <td class="views-field views-field-name" > <a href="/people/james-aspnes" title="View user profile." class="username">James Aspnes</a>, PhD (CS) 1992, Carnegie-Mellon University; SM (EECS) 1987, Massachusetts Institute of Technology; SB (Math) 1987, Massachusetts Institute of Technology. Joined Yale Faculty 1993. <br />Professor of Computer Science; Director of Undergraduate Studies Computer Science, Spring 2016 <br />AKW 401, 51 Prospect St, New Haven, CT 06511-8937<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000<br /><a href="http://www.cs.yale.edu/homes/aspnes/">Website</a> </td> <td class="views-field views-field-edit-node" > </td> </tr>\n<tr class="even"> <td class="views-field views-field-picture" > <a href="/people/mariana-raykova"></a> </td> <td class="views-field views-field-name" > <a href="/people/mariana-raykova" title="View user profile." class="username">Mariana Raykova</a>, Ph.D., Columbia University; B.A., Bard College <br />Assistant Professor<br />AKW 404, 51 Prospect St, New Haven, CT 06511-8937<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000</td> <td class="views-field views-field-edit-node" > </td> </tr>\n</tbody></table>'

CPSC_2020 = '<table class="views-table cols-0"><tbody>\n<tr class="odd views-row-first"> <td class="views-field views-field-picture"> <a href="/people/dana-angluin"></a> </td> <td class="views-field views-field-name"> <a href="/people/dana-angluin" title="View user profile." class="username">Dana Angluin</a>, B.A., Ph.D. University of California at Berkeley, 1969, 1976. Joined Yale Faculty 1979. <br />Professor of Computer Science <br />AKW 414, 51 Prospect St, New Haven, CT 06511<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000</td> <td class="views-field views-field-edit-node"> </td> </tr>\n<tr class="even"> <td class="views-field views-field-picture"> <a href="/people/anurag-khandelwal"></a> </td> <td class="views-field views-field-name"> <a href="/people/anurag-khandelwal" title="View user profile." class="username">Anurag Khandelwal</a>, PhD Uni\xadversity of Cali\xadfor\xadnia, Berke\xadley. Joined Yale Faculty January 2020. <br />Assistant Professor<br />AKW 205, 51 Prospect Street, New Haven, CT 06511<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br /><a href="http://anuragkhandelwal.com/">Website</a> </td> <td class="views-field views-field-edit-node"> </td> </tr>\n<tr class="odd"> <td class="views-field views-field-picture"> <a href="/people/dragomir-radev"></a> </td> <td class="views-field views-field-name"> <a href="/people/dragomir-radev" title="View user profile." class="username">Dragomir Radev</a>, Ph.D. Computer Science; Columbia University <br />A. Bartlett Giamatti Professor of Computer Science<br />Room 319, 17 Hillhouse Avenue, New Haven, CT 06511<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000<br /><a href="http://www.cs.yale.edu/~radev/">Website</a> </td> <td class="views-field views-field-edit-node"> </td> </tr>\n</tbody></table>'

CPSC_2024 = '<table class="views-table cols-0"><tbody>\n<tr class="odd clickable views-row-first"> <td class="views-field views-field-picture"> </td> <td class="views-field views-field-name"> <a href="/people/james-aspnes" title="View user profile." class="username">James Aspnes</a>, PhD (CS) 1992, Carnegie-Mellon University; SM (EECS) 1987, Massachusetts Institute of Technology; SB (Math) 1987, Massachusetts Institute of Technology. Joined Yale Faculty 1993. <br />Harold W. Cheel Professor of Computer Science<br />AKW 401, 51 Prospect St, New Haven, CT 06511<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: 000-000-0000<br /><a href="http://www.cs.yale.edu/homes/aspnes/">Website</a> </td> <td class="views-field views-field-edit-node"> </td> </tr>\n<tr class="even clickable"> <td class="views-field views-field-picture"> </td> <td class="views-field views-field-name"> <a href="/people/arman-cohan" title="View user profile." class="username">Arman Cohan</a>, Ph.D., Computer Science, 2018 Georgetown University. Joined Yale Faculty January 2023. <br />Assistant Professor<br />HH 326, 17 Hillhouse Avenue, New Haven, CT 06511<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br /><a href="http://armancohan.com/">Website</a> </td> <td class="views-field views-field-edit-node"> </td> </tr>\n<tr class="even clickable"> <td class="views-field views-field-picture"> </td> <td class="views-field views-field-name"> <a href="/people/smita-krishnaswamy" title="View user profile." class="username">Smita Krishnaswamy</a>, Ph.D., University of Michigan; M.S., University of Michigan; B.A., Kalamazoo College, B.S., University of Michigan. Joined Yale Faculty in 2015 <br />Associate Professor of Computer Science and Genetics<br />Dunham Lab 227<br /><a href="mailto:person@yale.edu">person@yale.edu</a><br />Phone: +1 (734) 678-7428<br /><a href="https://www.krishnaswamylab.org/">Website</a> </td> <td class="views-field views-field-edit-node"> </td> </tr>\n</tbody></table>'


def _rows(html):
    return [(r['name_listed'], r['titles'], r['profile'], r['homepage']) for r in F.yale_cpsc_table(html)]


def test_cpsc_2016_rows_keep_title_line_only():
    rows = _rows(CPSC_2016)
    assert [r[0] for r in rows] == ['Daniel Abadi', 'James Aspnes', 'Mariana Raykova']
    assert rows[0][1] == ['Associate Professor of Computer Science']
    assert rows[1][1][0].startswith('Professor of Computer Science; Director of Undergraduate Studies')
    assert rows[2][1] == ['Assistant Professor']
    assert all('New Haven' not in str(r) and 'AKW' not in str(r) and '@' not in str(r) for r in rows)


def test_cpsc_2020_homepage_and_soft_hyphens():
    rows = _rows(CPSC_2020)
    assert [r[0] for r in rows] == ['Dana Angluin', 'Anurag Khandelwal', 'Dragomir Radev']
    assert rows[1][1] == ['Assistant Professor'] and rows[1][3] == 'http://anuragkhandelwal.com/'
    assert rows[0][3] is None and rows[0][2] == '/people/dana-angluin'
    assert rows[2][1] == ['A. Bartlett Giamatti Professor of Computer Science']
    assert 'Phone' not in str(rows) and '000-' not in str(rows)


def test_cpsc_2024_unlinked_picture_and_detector():
    rows = _rows(CPSC_2024)
    assert len(rows) == 3 and all(r[2].startswith('/people/') for r in rows)
    assert F.FORMATS['yale_cpsc_table'][1].search(CPSC_2024)
    assert not F.is_paged(CPSC_2024)
    assert F.yale_cpsc_table('<html><p>nothing</p></html>') == []


ENG_RENDERED = '<div class="facultyBlock"><div style=""><div class="container mx-auto px-4 pt-8"><div><div class="px-4 lg:px-8 py-6 bg-x-light-gray"><h2>Primary Faculty</h2></div> <div class="px-4 lg:px-8 py-8 lg:py-16 bg-white"><div class="grid grid-cols-2"><a target="_self" href="/academic-study/departments/computer-science/faculty/james-aspnes" class="block faculty-department-item"> <h3 class="mb-0 pb-3">James Aspnes <em class="fa fa-arrow-right text-light-blue"></em></h3> <h4>Harold W. Cheel Professor</h4></a><a target="_self" href="/academic-study/departments/computer-science/faculty/yang-cai" class="block faculty-department-item"> <h3 class="mb-0 pb-3">Yang Cai <em class="fa fa-arrow-right text-light-blue"></em></h3> <h4>Professor</h4></a></div></div></div><div><div class="px-4 lg:px-8 py-6 bg-x-light-gray"><h2>Instructional Faculty</h2></div> <div class="px-4 lg:px-8 py-8 lg:py-16 bg-white"><div class="grid grid-cols-2"><a target="_self" href="/academic-study/departments/computer-science/faculty/timos-antonopoulos" class="block faculty-department-item"> <h3 class="mb-0 pb-3">Timos Antonopoulos <em class="fa fa-arrow-right text-light-blue"></em></h3> <h4>Research Scientist and Lecturer</h4></a></div></div></div><div><div class="px-4 lg:px-8 py-6 bg-x-light-gray"><h2>Emeritus Faculty</h2></div> <div class="px-4 lg:px-8 py-8 lg:py-16 bg-white"><div class="grid grid-cols-2"><a target="_self" href="/academic-study/departments/computer-science/faculty/dana-angluin" class="block faculty-department-item"> <h3 class="mb-0 pb-3">Dana Angluin <em class="fa fa-arrow-right text-light-blue"></em></h3> <h4>Professor Emeritus</h4></a></div></div></div></div></div></div>'


def test_engineering_rendered_cards_keep_group_and_short_title():
    rows = F.yale_engineering_cards(ENG_RENDERED)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [('James Aspnes', ['Harold W. Cheel Professor'], 'Primary Faculty'), ('Yang Cai', ['Professor'], 'Primary Faculty'), ('Timos Antonopoulos', ['Research Scientist and Lecturer'], 'Instructional Faculty'), ('Dana Angluin', ['Professor Emeritus'], 'Emeritus Faculty')]
    assert all(r['profile'].startswith('/academic-study/departments/computer-science/faculty/') for r in rows)
    assert F.FORMATS['yale_engineering_cards'][1].search(ENG_RENDERED)
    assert F.yale_engineering_cards('<faculty :template="x"></faculty>') == []


# Yale College Programs of Study (catalog.yale.edu/ycps/...), faculty block cut from real Wayback captures (2018-06-17 capture = edition 2017-2018, kept whole)
# and from the 2026-2027 page (first lines of each rank).
YCPS_2018 = '<h4>FACULTY OF THE DEPARTMENT OF COMPUTER SCIENCE</h4>\n<p><strong>Professors  </strong>Dana Angluin, James Aspnes, †Dirk Bergemann, Martin Schultz (<em>Emeritus</em>), Zhong Shao (<em>Chair</em>), Avi Silberschatz</p>\n<p><strong>Associate Professors  </strong>Mahesh Balakrishnan, Minlan Yu</p>\n<p><strong>Assistant Professors  </strong>†Wenjun Hu, Ruzica Piskac</p>\n<p><strong>Senior Lecturer</strong>  Stephen Slade</p>\n<p><strong>Lecturers  </strong>Jason Hirschhorn, †Kyle Jensen, Xiyin Tang</p>\n<p>†A joint appointment with primary affiliation in another department or school.</p>\n\t\t\t</div>\n<div id="coursestextcontainer"><p><strong>CPSC 035b, Music</strong> Scott Petersen</p></div>'

YCPS_2026 = '<div id="facultytextcontainer" class="tab_content"><a name="facultytext"></a><h4>FACULTY OF THE DEPARTMENT OF COMPUTER SCIENCE</h4>\n<p><strong>Professors </strong>Dana Angluin (<em>Emeritus</em>), *Dirk Bergemann, †Vladimir Rokhlin</p>\n<p><strong>Senior Research Scientists</strong> Robert Bjornson, Andrew Sherman</p>\n<p><strong>Lecturers </strong>Timothy Barron, Xiuye (Sue) Chen, <span>Ozan Erat, Jay Lim </span></p>\n<p>*A secondary appointment with a primary affiliation in another department or school.</p>\n<p>For a complete list visit the <a href="https://cpsc.yale.edu/">department website</a>.</p></div>'


def _ycps(html):
    return [(r['name_listed'], r['titles'][0], r['division']) for r in F.yale_ycps_faculty(html)]


def test_ycps_2018_ranks_qualifiers_and_joint_marks():
    rows = _ycps(YCPS_2018)
    assert [r[0] for r in rows] == ['Dana Angluin', 'James Aspnes', 'Dirk Bergemann', 'Martin Schultz', 'Zhong Shao', 'Avi Silberschatz', 'Mahesh Balakrishnan', 'Minlan Yu', 'Wenjun Hu', 'Ruzica Piskac', 'Stephen Slade', 'Jason Hirschhorn', 'Kyle Jensen', 'Xiyin Tang']
    assert ('Dirk Bergemann', 'Professor', 'joint appointment') in rows and ('Martin Schultz', 'Professor Emeritus', None) in rows
    assert ('Zhong Shao', 'Professor Chair', None) in rows and ('Stephen Slade', 'Senior Lecturer', None) in rows
    assert 'Scott Petersen' not in str(rows) and 'joint appointment with' not in str(rows)


def test_ycps_2026_secondary_marker_nickname_and_stop():
    rows = _ycps(YCPS_2026)
    assert rows == [('Dana Angluin', 'Professor Emeritus', None), ('Dirk Bergemann', 'Professor', 'secondary appointment'), ('Vladimir Rokhlin', 'Professor', 'joint appointment'),
                    ('Robert Bjornson', 'Senior Research Scientist', None), ('Andrew Sherman', 'Senior Research Scientist', None), ('Timothy Barron', 'Lecturer', None),
                    ('Xiuye (Sue) Chen', 'Lecturer', None), ('Ozan Erat', 'Lecturer', None), ('Jay Lim', 'Lecturer', None)]
    assert F.FORMATS['yale_ycps_faculty'][1].search(YCPS_2026) and not F.is_paged(YCPS_2026)
    assert F.yale_ycps_faculty('<html><p>nothing</p></html>') == []

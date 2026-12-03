import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

# Trimmed from the Wayback capture www.mpi-inf.mpg.de/departments, 2017-06-05.
INF_2017 = '''<div class="box_header department_overview" style="background-color:rgba(165, 11, 15, 1);">
<div class="department_number">D1</div><div class="department_title">
<h1><a class="department_header" href="/departments/algorithms-complexity/" title="Department D1: Algorithms and Complexity">Algorithms and Complexity</a></h1>
<a href="http://people.mpi-inf.mpg.de/~mehlhorn" style="text-decoration:none;">Prof. Dr. Kurt Mehlhorn</a></div></div>
<div class="box_content"><table class="contenttable"><tbody><tr> <td> <a href="departments/algorithms-complexity/research/combinatorics-computing-and-randomness/">Combinatorics, Computing, and Randomness</a> </td>
<td> Dr.&nbsp;<a href="http://people.mpi-inf.mpg.de/%7Ehsun/" target="_blank">He Sun</a> </td> </tr>
<tr> <td> <a href="departments/algorithms-complexity/research/combinatorial-optimization/">Combinatorial Optimization</a> </td>
<td> Dr.&nbsp;<a href="http://people.mpi-inf.mpg.de/%7Ekarrenba/">Andreas Karrenbauer</a><br />Prof. Dr.&nbsp;<a href="http://people.mpi-inf.mpg.de/~mehlhorn/">Kurt Mehlhorn</a></td> </tr></tbody></table></div>
<div class="box_header department_overview"><div class="department_number">D2</div><div class="department_title">
<h1><a href="/departments/computer-vision-and-multimodal-computing/">Computer Vision and Multimodal Computing</a></h1>
<a href="http://www.mpi-inf.mpg.de/~schiele">Prof. Dr. Bernt Schiele</a></div></div>'''


def test_mpg_inf_departments_2017_directors_and_group_leaders():
    fmt, rows = F.parse(INF_2017)
    assert fmt == 'mpg_inf_departments_2017'
    got = [(r['name_listed'], r['division'], r['titles'][0]) for r in rows]
    assert got == [
        ('Kurt Mehlhorn', 'Director', 'D1 Algorithms and Complexity'),
        ('He Sun', 'Research group leader', 'Combinatorics, Computing, and Randomness'),
        ('Andreas Karrenbauer', 'Research group leader', 'Combinatorial Optimization'),
        ('Kurt Mehlhorn', 'Research group leader', 'Combinatorial Optimization'),
        ('Bernt Schiele', 'Director', 'D2 Computer Vision and Multimodal Computing'),
    ]
    assert rows[0]['quote'] == 'D1 Algorithms and Complexity Prof. Dr. Kurt Mehlhorn'
    assert rows[1]['quote'] == 'Combinatorics, Computing, and Randomness Dr. He Sun'


def test_mpg_name_strips_honorifics_and_keeps_the_printed_role():
    # 2020-08-04 capture of www.mpi-inf.mpg.de/departments
    assert F._mpg_name('Prof. Anja Feldmann, Ph.D. (Acting Director)') == ('Anja Feldmann', 'Acting Director')
    assert F._mpg_name('Prof. Dr.\xa0Kurt Mehlhorn') == ('Kurt Mehlhorn', None)
    assert F._mpg_name('Dr.-Ing. Tobias Fiebig') == ('Tobias Fiebig', None)


# Trimmed from the live capture of www.mpi-inf.mpg.de/departments stored in school-captures.sqlite (2026-12-02).
INF_2022 = '''<div class="department-header department-header--d1"><div class="department-header__number">
    D1
  </div><h2 class="department-header__title">
    Algorithms and Complexity
  </h2><div class="department-header__director">
    Prof. Danupon Na Nongkai, Ph.D.
  </div></div>
<div class="table-resp-ct"><table class="contenttable"><tbody><tr><td><a href="/departments/algorithms-complexity/research/algorithmic-game-theory" title="x">Algorithmic Game Theory</a></td><td><a href="https://people.mpi-inf.mpg.de/~mehlhorn/" target="_blank" rel="noreferrer">Prof.&nbsp;Dr.&nbsp;Kurt Mehlhorn</a></td></tr><tr><td><a href="/departments/algorithms-complexity/research/approximation-algorithms">Approximation Algorithms</a></td><td><a href="/departments/algorithms-complexity/people/current-members/evangelos-kipouridis" target="_blank">Evangelos Kipouridis, PhD</a></td></tr></tbody></table></div>
<div class="department-header department-header--d2"><div class="department-header__number">D2</div><h2 class="department-header__title">Computer Vision and Machine Learning</h2><div class="department-header__director">Prof. Dr. Bernt Schiele</div></div>'''


def test_mpg_inf_departments_2022_headers_and_tables():
    fmt, rows = F.parse(INF_2022)
    assert fmt == 'mpg_inf_departments_2022'
    assert [(r['name_listed'], r['division'], r['titles'][0]) for r in rows] == [
        ('Danupon Na Nongkai', 'Director', 'D1 Algorithms and Complexity'),
        ('Kurt Mehlhorn', 'Research group leader', 'Algorithmic Game Theory'),
        ('Evangelos Kipouridis', 'Research group leader', 'Approximation Algorithms'),
        ('Bernt Schiele', 'Director', 'D2 Computer Vision and Machine Learning')]
    assert rows[0]['quote'] == 'D1 Algorithms and Complexity Prof. Danupon Na Nongkai, Ph.D.'


# Trimmed from the Wayback capture www.mpi-sws.org/people/, 2019-07-20.
SWS_2019 = '''<h2 class="page__section-hd">Faculty</h2>
<section class="section"><header class="section__hd"><h3 class="section__ttl"></h3></header><div class="section__bd"><div class="people__lst">
<div class="people__itm"><a href="https://www.mpi-sws.org/people/dreyer/" class="people__ct people__lnk"><article class="person"><header class="person__hd">
<h4 class="person__name">Derek Dreyer</h4></header></article></a></div></div></div></section>
<section class="section"><header class="section__hd"><h3 class="section__ttl">Research Group Leaders</h3></header><div class="section__bd"><div class="people__lst">
<div class="people__itm"><a href="https://www.mpi-sws.org/people/cikenmey/" class="people__ct people__lnk"><article class="person"><header class="person__hd">
<h4 class="person__name">Christian Ikenmeyer</h4></header></article></a></div></div></div></section>
<section class="section"><header class="section__hd"><h3 class="section__ttl">Visiting Researchers</h3></header><div class="section__bd">
<div class="people__itm"><a href="https://x/" class="people__lnk"><article class="person"><h4 class="person__name">A Visitor</h4></article></a></div></div></section>
<h2 class="page__section-hd">Doctoral Students and Interns</h2>
<section class="section"><header class="section__hd"><h3 class="section__ttl">Doctoral Students</h3></header><div class="section__bd">
<div class="people__itm"><a href="https://x/s" class="people__lnk"><article class="person"><h4 class="person__name">A Student</h4></article></a></div></div></section>'''


def test_mpg_sws_people_cards_keep_only_faculty_sections():
    fmt, rows = F.parse(SWS_2019)
    assert fmt == 'mpg_sws_people_cards'
    assert [(r['name_listed'], r['titles'], r['quote_parts'], r['profile']) for r in rows] == [
        ('Derek Dreyer', ['Faculty'], ['Derek Dreyer', 'Faculty'], 'https://www.mpi-sws.org/people/dreyer/'),
        ('Christian Ikenmeyer', ['Research Group Leaders'], ['Christian Ikenmeyer', 'Research Group Leaders'], 'https://www.mpi-sws.org/people/cikenmey/')]


# Trimmed from the Wayback capture www.mpi-sp.org/4245/faculty, 2022-05-21.
SP_2022 = '''<p><strong><a class="external" href="https://www.mpi-sp.org/person/105992/4671">Gilles Barthe</a></strong>&nbsp;is a founding director of MPI-SP. His research interests lie in programming languages.</p>
<p><strong><a class="external" href="https://asiabiega.github.io" target="_blank">Asia J. Biega</a></strong> is a tenure-track faculty member at MPI-SP leading the Responsible Computing group. Her research centers on privacy.</p>
<p><strong><a class="external" href="https://example.org/x">Someone</a></strong> works on cryptography.</p>'''


def test_mpg_sp_faculty_bios_first_sentence_is_the_title():
    fmt, rows = F.parse(SP_2022)
    assert fmt == 'mpg_sp_faculty_bios'
    assert [(r['name_listed'], r['titles'][0]) for r in rows] == [
        ('Gilles Barthe', 'is a founding director of MPI-SP'),
        ('Asia J. Biega', 'is a tenure-track faculty member at MPI-SP leading the Responsible Computing group')]
    assert rows[0]['quote'] == 'Gilles Barthe is a founding director of MPI-SP'


def test_mpg_inf_departments_any_reads_both_site_eras():
    assert [r['name_listed'] for r in F.mpg_inf_departments_any(INF_2017)][:1] == ['Kurt Mehlhorn']
    assert [r['name_listed'] for r in F.mpg_inf_departments_any(INF_2022)][:1] == ['Danupon Na Nongkai']


# Trimmed from the live capture of www.mpg.de/1342929/intelligent-systems-tuebingen stored in school-captures.sqlite (2026-12-02).
MPGDE_TUE = '''<div class="teaser-list tab-pane active collapse" id="leitung"><div id="members-list">
<div class="teaser teaser-horizontal"><div class="row"><div class="col-sm-8"><div class="text-box"><div class="meta-information">
<a class="h2 green" href="/17065604/intelligent-systems-tuebingen-hardt">Moritz Hardt</a></div><div>
<p class="topic">Department Social Foundations of Computation</p><div class="phone"><a href="tel:+497071601-1788">+49 7071 601-1788</a></div>
<div class="email"><a href="mailto:x">kloehr@...</a></div></div></div></div></div></div>
<div class="teaser teaser-horizontal"><div class="row"><div class="col-sm-8"><div class="text-box"><div class="meta-information">
<a class="h2 green" href="/x/black">Michael J. Black, em.</a></div><div><p class="topic">Department Perceiving Systems</p></div></div></div></div></div>
</div></div>'''


def test_mpg_mpgde_institute_directors_keeps_department_and_emeritus_marker():
    fmt, rows = F.parse(MPGDE_TUE)
    assert fmt == 'mpg_mpgde_institute_directors'
    assert [(r['name_listed'], r['division'], r['titles']) for r in rows] == [
        ('Moritz Hardt', 'Social Foundations of Computation', ['Department Social Foundations of Computation', 'Directors']),
        ('Michael J. Black', 'Perceiving Systems', ['Department Perceiving Systems', 'Directors', 'em.'])]
    assert rows[1]['quote_parts'] == ['Michael J. Black, em.', 'Department Perceiving Systems', 'Directors']
    assert 'tel:' not in str(rows) and '@' not in str(rows)


# Trimmed from the Wayback capture www.cis.mpg.de/is/, 2016-04-27.
CIS_IS_2016 = '''<h3>Directors in the Area of Computer Science</h3>
<p><span style="color: #6e9dbf"><a href="http://ps.is.tuebingen.mpg.de/person/black" target="_blank">Michael J. Black</a></span><br />
Perceiving Systems</p>
<p><span style="color: #6e9dbf"><a href="http://ei.is.tuebingen.mpg.de/person/bs" target="_blank">Bernhard Schölkopf</a></span><br />
Empirical Inference</p>
<h3>Imprint</h3><p><a href="x">Not a director</a><br />Nothing</p>'''


def test_mpg_cis_institute_directors_heading_and_department():
    fmt, rows = F.parse(CIS_IS_2016)
    assert fmt == 'mpg_cis_institute_directors'
    assert [(r['name_listed'], r['division'], r['titles'][0]) for r in rows] == [
        ('Michael J. Black', 'Perceiving Systems', 'Directors in the Area of Computer Science'),
        ('Bernhard Schölkopf', 'Empirical Inference', 'Directors in the Area of Computer Science')]


# Trimmed from the Wayback capture www.cis.mpg.de/is/, 2024-08-05 (the later theme puts the heading and the paragraphs in separate modules).
CIS_IS_2024 = '''<div class="et_pb_text_inner"><h3>Directors</h3></div></div><div class="et_pb_module et_pb_code"><div class="et_pb_code_inner">
<p><a href="https://ps.is.tuebingen.mpg.de/person/black">Michael J. Black</a><br>Perceiving Systems</p><p><a href="https://mrtz.org/">Moritz Hardt</a><br>Social Foundations of Computation</p>
<p><a href="https://hi.is.mpg.de/~kjk">Katherine J. Kuchenbecker</a><br>Haptic Intelligence</p></div></div><div><h3>Other</h3><p><a href="x">Nobody</a><br>Else</p></div>'''


def test_mpg_cis_institute_directors_2024_layout():
    rows = F.mpg_cis_institute_directors(CIS_IS_2024)
    assert [(r['name_listed'], r['division'], r['titles'][0]) for r in rows] == [
        ('Michael J. Black', 'Perceiving Systems', 'Directors'), ('Moritz Hardt', 'Social Foundations of Computation', 'Directors'),
        ('Katherine J. Kuchenbecker', 'Haptic Intelligence', 'Directors')]

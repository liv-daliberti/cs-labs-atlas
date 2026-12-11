import importlib.util
from pathlib import Path

_TOOLS = Path(__file__).resolve().parents[1] / 'tools'
_spec = importlib.util.spec_from_file_location('listing_formats_unc_test', _TOOLS / 'listing_formats.py')
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)


def wrap(body):
    return '<div id="facultytextcontainer" class="tab_content" role="tabpanel"> <a name="facultytext"></a>' + body + ' </div> <div id="coursestextcontainer">'


# Excerpts of stored Wayback captures of catalog.unc.edu (CourseLeaf): undergraduate computer-science 2020-08-11, graduate statistics-operations-research 2016-10-07,
# graduate information-library-science 2016-10-07, undergraduate information-library-science 2024-05-18, undergraduate data-science-society 2024-06-19.
CS_2020 = wrap('''<h2 class="body-sanserif-bold">Professors</h2> <p class="body-with-no-indent-no-space">Stan Ahalt, Ron Alterovitz, James Anderson, Gary Bishop, David Stotts.</p>
<h2 class="body-sanserif-bold">Assistant Professors</h2> <p class="body-with-no-indent-no-space">Mohit Bansal, Bo Dai (beginning fall 2020), Colin Raffel (beginning fall 2020), Cynthia Sturton.</p>
<h2 class="body-sanserif-bold">Research Associate Professors</h2> <p class="body-with-no-indent-no-space">Jay Aikat,Alexander C. Berg, Martin Styner.</p>
<h2 class="body-sanserif-bold">Professors Emeriti</h2> <p class="body-with-no-indent-no-space">Frederick P. Brooks Jr., Peter Calingaert, William A. Wright.</p>''')

STOR_GRAD_2016 = wrap('''<h2>Professors</h2> <p><strong>Amarjit Budhiraja (2),</strong> Probability, Stochastic Analysis, Stochastic Control<br/> <strong>Yufeng Liu (8) Carolina Center for Genome Sciences,</strong> Statistical Machine Learning, Data Mining<br/> <strong>James Stephen Marron (10) Amos Hawley Distinguished Professor,</strong> Object-Oriented Data Analysis, Visualization, Smoothing</p>
<h2>Lecturers</h2> <p><strong>Robin Cunningham,</strong> Actuarial Models<br/> <strong>Charles Dunn,</strong> Actuarial Models</p>
<h2>Joint Professors</h2> <p><strong>Joseph Ibrahim,</strong> Alumni Distinguished Professor of Biostatistics, Bayesian Methods, Missing Data<br/> <strong>Jayashankar Swaminathan,</strong> Benjamin Cone Research Professor, Kenan&ndash;Flagler Business School, Supply Chain</p>
<h2>Professors Emeriti</h2> <p class="body"><strong>Charles R. Baker<br/> George S. Fishman<br/> Shaler Stidham Jr.<br/> Jon W. Tolle</strong></p>''')

SILS_GRAD_2016 = wrap('''<h2>Professors</h2> <p class="body"><strong>Stephanie W. Haas<br/> Gary J. Marchionini,</strong> Cary C. Boshamer Distinguished Professor<br/> <strong>Javed Mostafa</strong><br/> <strong>Arcot Rajasekar,</strong> Frances Carroll McColl Term Professor</p>
<h2>Adjunct Faculty</h2> <p class="body"><strong>Kelly Anderson<br/> Deborah Balsamo, </strong>Environmental Protection Agency<br/> <strong>Angela Bardeen<br/> Todd Barlow,</strong> SAS</p>''')

SILS_UG_2024 = wrap('''<h2>Professors</h2> <p class="body-with-no-indent-no-space">Jaime Arguello, Robert Capra, Christopher (Cal) Lee, Gary Marchionini (Cary C. Boshamer Distinguished Professor), Helen R. Tibbo. </p>
<h2 class="body-sanserif-bold">Assistant Professors</h2> <p class="body-with-no-indent-no-space">Marijel (Maggie) Melo, Francesca Tripodi.</p>''')

SDS_UG_2024 = wrap('''<h2>Professors</h2> <p>Stan Ahalt, David Aldalssteinson, Terry Magnuson.</p> <h2>Associate Professors </h2> <p>Youzuo Lin, Yifei Lou.</p>
<h2>Teaching Professors</h2> <p>Richard Marks, David Yokum. </p>''')


def names(es):
    return [(e['name_listed'], e['titles']) for e in es]


def test_comma_list_keeps_rank_headings_and_notes():
    es = F.unc_catalog_faculty(CS_2020)
    assert len(es) == 15
    assert names(es)[0] == ('Stan Ahalt', ['Professors'])
    assert ('Bo Dai', ['Assistant Professors']) in names(es)
    assert [e['appointment_note'] for e in es if e['name_listed'] in ('Bo Dai', 'Colin Raffel')] == ['beginning fall 2020'] * 2
    assert ('Alexander C. Berg', ['Research Associate Professors']) in names(es)
    assert ('Frederick P. Brooks Jr.', ['Professors Emeriti']) in names(es)
    assert ('William A. Wright', ['Professors Emeriti']) in names(es)


def test_graduate_stor_lines_drop_sections_and_research_areas():
    es = F.unc_catalog_faculty(STOR_GRAD_2016)
    assert len(es) == 11
    assert names(es)[0] == ('Amarjit Budhiraja', ['Professors'])
    assert ('Yufeng Liu', ['Professors']) in names(es)
    assert ('James Stephen Marron', ['Professors', 'Amos Hawley Distinguished Professor']) in names(es)
    assert ('Robin Cunningham', ['Lecturers']) in names(es)
    assert ('Joseph Ibrahim', ['Joint Professors', 'Alumni Distinguished Professor of Biostatistics']) in names(es)
    assert ('Jayashankar Swaminathan', ['Joint Professors', 'Benjamin Cone Research Professor']) in names(es)
    assert ('Shaler Stidham Jr.', ['Professors Emeriti']) in names(es)
    assert not any('Probability' in e['name_listed'] or any(ch.isdigit() for ch in e['name_listed']) for e in es)


def test_sils_graduate_strong_lines_with_distinctions_and_adjunct_affiliations():
    es = F.unc_catalog_faculty(SILS_GRAD_2016)
    assert len(es) == 8
    assert ('Gary J. Marchionini', ['Professors', 'Cary C. Boshamer Distinguished Professor']) in names(es)
    assert ('Javed Mostafa', ['Professors']) in names(es)
    assert ('Deborah Balsamo', ['Adjunct Faculty']) in names(es)
    assert ('Todd Barlow', ['Adjunct Faculty']) in names(es)
    assert not any(e['name_listed'] in ('SAS', 'Environmental Protection Agency') for e in es)


def test_sils_undergraduate_nicknames_and_parenthetical_chairs():
    es = F.unc_catalog_faculty(SILS_UG_2024)
    assert len(es) == 7
    assert ('Christopher (Cal) Lee', ['Professors']) in names(es)
    assert ('Gary Marchionini', ['Professors', 'Cary C. Boshamer Distinguished Professor']) in names(es)
    assert ('Marijel (Maggie) Melo', ['Assistant Professors']) in names(es)


def test_sds_undergraduate_and_quote_parts_are_verbatim():
    es = F.unc_catalog_faculty(SDS_UG_2024)
    assert len(es) == 7
    assert ('Richard Marks', ['Teaching Professors']) in names(es)
    flat = ' '.join(SDS_UG_2024.replace('<', ' <').split())
    assert all(p in SDS_UG_2024 or p in flat for e in es for p in e['quote_parts'])
    assert all('@' not in p for e in es for p in e['quote_parts'])


def test_format_is_registered_and_detected_and_not_paged():
    # the charter pins format = unc_catalog_faculty: rice_ga_catalog (main) also matches CourseLeaf's facultytextcontainer and is registered first
    assert 'unc_catalog_faculty' in F.FORMATS
    assert F.parse(CS_2020, 'unc_catalog_faculty')[0] == 'unc_catalog_faculty'
    assert not F.is_paged(CS_2020)
    assert F.unc_catalog_faculty('<div id="facultytextcontainer"> </div>') == []
    assert F.unc_catalog_faculty('<html></html>') == []


def test_parenthetical_role_leaves_a_clean_name_and_bold_names_win_over_research_text():
    es = F.unc_catalog_faculty(wrap('<h3>Clinical Professor</h3><p>Paul Jones (Director, ibiblio).</p>'))
    assert names(es) == [('Paul Jones', ['Clinical Professor', 'Director, ibiblio'])]
    es = F.unc_catalog_faculty(wrap('<h2>Joint Professors</h2><p><strong>Jason Fine</strong> (Biostatistics) Nonparametrics<br/> <strong>Michael Kosorok (Biostatistics),</strong> Empirical Processes<br/>Probabilistic Combinatorial Optimization</p>'))
    assert [n for n, _ in names(es)] == ['Jason Fine', 'Michael Kosorok']

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

# Fixtures are rows cut from stored Wayback captures of the UBC department listings (sample years 2016-2025); contact cells (e-mail, phone, office) are removed.

CS_2016 = '''<table class="views-table cols-4"><caption>Faculty</caption><tbody><tr class="odd views-row-first"> <td class="views-field views-field-title"> <a href="/people/donald-acton">Donald Acton</a> </td> <td class="views-field views-field-field-person-job-title-value"> Senior Instructor </td>   </tr><tr class="even"> <td class="views-field views-field-title"> <a href="/people/bill-aiello">Bill Aiello</a> </td> <td class="views-field views-field-field-person-job-title-value"> Professor </td>   </tr></tbody></table><table class="views-table cols-4"><caption>Adjunct Professor &amp; Affiliates</caption><tbody><tr class="odd"> <td class="views-field views-field-title"> <a href="/people/robert-bridson">Robert Bridson</a> </td> <td class="views-field views-field-field-person-job-title-value"> Adjunct Professor<br/><em>until June 30, 2016</em> </td>   </tr></tbody></table>'''

CS_2021 = '''<h2>Faculty</h2><table><tbody><tr> <td class="profile-image views-field views-field-field-person-img"> <a href="/people/donald-acton" hreflang="und"> </a> </td> <td class="views-field views-field-field-person-lname is-active views-field-field-person-hp views-field-field-person-google-scholar" headers="view-field-person-lname-table-column"><a class="contact-content-name" href="/people/donald-acton">Donald Acton</a> </td> <td class="views-field views-field-field-person-job-title views-field-field-person-email views-field-field-person-building views-field-field-person-office-phone views-field-field-person-status" headers="view-field-person-job-title-table-column"><span class="contact-content-job-title">Associate Professor of Teaching</span> </td>  </tr><tr> <td class="profile-image views-field views-field-field-person-img"> <a href="/people/meghan-allen" hreflang="und"> </a> </td> <td class="views-field views-field-field-person-lname is-active views-field-field-person-hp views-field-field-person-google-scholar" headers="view-field-person-lname-table-column"><a class="contact-content-name" href="/people/meghan-allen">Meghan Allen</a> </td> <td class="views-field views-field-field-person-job-title views-field-field-person-email views-field-field-person-building views-field-field-person-office-phone views-field-field-person-status" headers="view-field-person-job-title-table-column"><span class="contact-content-job-title">Associate Professor of Teaching</span></td>  </tr></tbody></table>'''

ECE_2018 = '''<table class="views-table cols-56"><tbody><tr class="odd views-row-first"> <td class="views-field views-field-title"> <a href="/faculty/tor-aamodt">Tor Aamodt</a><br/>Professor </td> </tr><tr class="even"> <td class="views-field views-field-title"> <a href="/faculty/purang-abolmaesumi">Purang Abolmaesumi</a><br/>Professor </td> </tr></tbody></table>'''

ECE_2023 = '''<table><tbody><tr class="row-2 even"> <td class="column-2"><a href="https://ece.ubc.ca/tor-aaamodt/">Tor Aamodt</a></td> <td class="column-3">Professor</td> </tr><tr class="row-3 odd"> <td class="column-2"><a href="https://ece.ubc.ca/purang-abolmaesumi/">Purang Abolmaesumi </a></td> <td class="column-3">Professor;<br/> Associate Head, Research</td> </tr></tbody></table>'''

STAT_2016 = '''<h3>Faculty</h3><div class="personTable"><table><tr><th>Name</th></tr><tr> <td><a name="_Graduate Advisor"></a><a href="Home/index.php?person=Graduate Advisor">GRADUATE ADVISER</a></td> <td>Jiahua Chen</td> </tr><tr> <td><a name="_Undergradate Adviser "></a><a href="Home/index.php?person=Undergradate Adviser ">UNDERGRADUATE ADVISER</a></td> <td>Harry Joe </td> </tr><tr> <td><a name="_bouchard"></a><a href="Home/index.php?person=bouchard">Alexandre Bouchard-Côté </a></td> <td>Assistant Professor </td> </tr></table></div>'''

STAT_2018 = '''<table class="views-table"><caption>Faculty</caption><tbody><tr class="odd views-row-first"> <td class="views-field views-field-name"> <a about="/users/marie-auger-methe" class="username" datatype="" href="/users/marie-auger-methe" property="foaf:name" title="View user profile." typeof="sioc:UserAccount" xml:lang="">Marie Auger-Méthé</a> </td> <td class="views-field views-field-field-position"> Assistant Professor </td> </tr><tr class="even"> <td class="views-field views-field-name"> <a about="/users/alexandre-bouchard-cote" class="username" datatype="" href="/users/alexandre-bouchard-cote" property="foaf:name" title="View user profile." typeof="sioc:UserAccount" xml:lang="">Alexandre Bouchard-Côté</a> </td> <td class="views-field views-field-field-position"> Associate Professor </td> </tr></tbody></table>'''

STAT_2022 = '''<h2>Faculty</h2><table class="views-table"><tbody><tr class="odd views-row-first"> <td class="views-field views-field-name"> <a about="/users/marie-auger-methe" class="username" datatype="" href="/users/marie-auger-methe" property="foaf:name" title="View user profile." typeof="sioc:UserAccount" xml:lang="">Marie Auger-Méthé</a> </td> <td class="views-field views-field-field-position"> Assistant Professor, CRC Tier 2 </td> </tr><tr class="even"> <td class="views-field views-field-name"> <a about="/users/ben-bloem-reddy" class="username" datatype="" href="/users/ben-bloem-reddy" property="foaf:name" title="View user profile." typeof="sioc:UserAccount" xml:lang="">Ben Bloem-Reddy</a> </td> <td class="views-field views-field-field-position"> Assistant Professor </td> </tr></tbody></table>'''

STAT_2025 = '''<h2>Current Faculty</h2><div class="card bd-custom-card"><div class="card-body"><h5 class="card-title"><a href="/users/marie-auger-methe">Marie Auger-Méthé</a></h5><div class="card-text">Associate Professor, CRC Tier 2</div></div></div><div class="card bd-custom-card"><div class="card-body"><h5 class="card-title"><a href="/users/ben-bloem-reddy">Ben Bloem-Reddy</a></h5><div class="card-text">Assistant Professor</div></div></div><h2>Emeritus Faculty</h2><div class="card bd-custom-card"><div class="card-body"><h5 class="card-title"><a href="/users/example">Example Emerita</a></h5><div class="card-text">Professor Emeritus</div></div></div><h2>In Memoriam</h2><div class="card bd-custom-card"><div class="card-body"><h5 class="card-title"><a href="/users/example2">Example Late</a></h5><div class="card-text"></div></div></div>'''

SLAIS_2016 = '''<table><tbody><tr><td valign="top" width="20%"></td><td valign="top" width="80%"><strong>Richard Arias-Hernandez<br/> </strong>B.Sc., M.Sc. (Universidad de Los Andes), Ph.D. (Rensselaer Polytechnic Institute)<strong><br/> </strong>Lecturer<br/> 484 IBLC<br/></td></tr><tr><td valign="top" width="20%"></td><td valign="top" width="80%"><strong>Caroline Haythornthwaite<br/> On leave July 2015 – June 2016<br/> </strong>B.Sc. (Trent University), M.A. (Toronto) M.I.S. (Toronto) Ph.D. (Toronto)<br/> Professor<br/> IBLC<br/> |</td></tr></tbody></table>'''

SLAIS_2018 = '''<table><tbody><tr><td valign="top" width="20%"></td><td valign="top" width="80%"><b>Muhammad Abdul-Mageed</b><br/> M.A. (Indiana University Bloomington), Double Ph.D. (Indiana University Bloomington)<br/> Assistant Professor<br/> 494 IBLC<br/> |</td></tr><tr><td valign="top" width="20%"></td><td valign="top" width="80%"><strong>Richard Arias-Hernandez<br/> </strong>B.Sc., M.Sc. (Universidad de Los Andes), Ph.D. (Rensselaer Polytechnic Institute)<strong><br/> </strong>Instructor<br/> 484 IBLC<br/></td></tr></tbody></table>'''

ISCHOOL_2021 = '''<div class="profile-cct-shell"><h2 class="fn n"><a href="http://slais2018.sites.olt.ubc.ca/profile/muhammad-abdul-mageed/" class="profile-permalink"><span class="first text-shell"><span class="given-name">Muhammad </span></span><span class="last text-shell"> <span class="family-name">Abdul-Mageed</span></span><span class="credentials text-shell">, <span class="honorific-suffix"></span></span></a></h2><div class="position"><span class="position text-shell"><span class="role">Assistant Professor</span></span></div></div><div class="profile-cct-shell"><h2 class="fn n"><a href="http://slais2018.sites.olt.ubc.ca/profile/rick-kopak/" class="profile-permalink"><span class="first text-shell"><span class="given-name">Rick</span></span><span class="last text-shell"> <span class="family-name">Kopak</span></span><span class="credentials text-shell">, <span class="honorific-suffix"></span></span></a></h2><div class="position"><span class="position text-shell"><span class="role">Associate Professor of Teaching</span></span></div></div>'''

ISCHOOL_2023 = '''<div class="element-item faculty full-time-faculty"><div class="profile-card"><a class="profile-link" href="https://ischool.ubc.ca/profile/eric-meyers/"><p class="name">Eric  Meyers</p></a><p class="title">Associate Professor  |  Doctoral Studies Committee Chair</p></div></div><div class="element-item faculty emeriti"><div class="profile-card"><a class="profile-link" href="https://ischool.ubc.ca/profile/erik-kwakkel/"><p class="name">Erik Kwakkel</p></a><p class="title">Professor  |  Director</p></div></div>'''

CMPS_2021 = '''<div class="element-item transition faculty datascience mathematics statistics" data-category="transition"><strong><a href=" https://cmps.ok.ubc.ca/about/contact/jeff-andrews/ "> Jeff Andrews</a></strong> | Assistant Professor | Data Science, Mathematics, Statistics | <p class="gradsuper">Graduate student supervisor</p><br/></div><div class="element-item transition gradstudent computerscience" data-category="transition"><strong><a href=" https://cmps.ok.ubc.ca/about/contact/ayazhan-akhmet/ "> Ayazhan Akhmet</a></strong> | MSc Student | Computer Science | <br/></div><div class="element-item transition sessionalfaculty mathematics" data-category="transition"><strong><a href=" https://cmps.ok.ubc.ca/about/contact/jeewon-yoo/ "> Jeewon Yoo</a></strong> | Sessional Instructor | Mathematics | | SCI 393<br/></div>'''

CMPS_2024 = '''<div class="row-fluid element-item transition faculty computerscience" data-category="transition"><div class="span2"><a href="https://cmps.ok.ubc.ca/about/contact/ifeoma-adaji/ "></a></div><div class="span10 profile-info"><strong><a href=" https://cmps.ok.ubc.ca/about/contact/ifeoma-adaji/ "> Ifeoma Adaji</a></strong> | Assistant Professor | Computer Science | <div class="supervisor"><p class="gradsuper gradsuper_label gradsuper_custom_label">Graduate student supervisor</p> <br/></div></div></div><div class="row-fluid element-item transition admin physics" data-category="transition"><div class="span2"><a href="https://cmps.ok.ubc.ca/about/contact/jordan-andrews/ "></a></div><div class="span10 profile-info"><strong><a href=" https://cmps.ok.ubc.ca/about/contact/jordan-andrews/ "> Jordan Andrews</a></strong> | Physics Laboratory Technician | Physics | <div class="supervisor"></div></div></div>'''


def pairs(rows):
    return [(r['name_listed'], r['titles']) for r in rows]


def test_cs_views_table_2016_keeps_first_title_line_and_group():
    rows = F.ubc_cs_any(CS_2016)
    assert pairs(rows) == [('Donald Acton', ['Senior Instructor']), ('Bill Aiello', ['Professor']), ('Robert Bridson', ['Adjunct Professor'])]
    assert [r['division'] for r in rows] == ['Faculty', 'Faculty', 'Adjunct Professor & Affiliates']
    assert not F.is_paged(CS_2016)
    assert 'mailto' not in str(rows)


def test_cs_contact_table_2021_reads_name_and_job_title_only():
    rows = F.ubc_cs_any(CS_2021)
    assert pairs(rows) == [('Donald Acton', ['Associate Professor of Teaching']), ('Meghan Allen', ['Associate Professor of Teaching'])]
    assert rows[0]['division'] == 'Faculty'
    assert F.ubc_cs_contact_table(CS_2021) == rows


def test_ece_views_table_2018_takes_rank_after_the_link():
    assert pairs(F.ubc_ece_any(ECE_2018)) == [('Tor Aamodt', ['Professor']), ('Purang Abolmaesumi', ['Professor'])]


def test_ece_tablepress_2023_joins_multi_line_rank():
    rows = F.ubc_ece_any(ECE_2023)
    assert pairs(rows) == [('Tor Aamodt', ['Professor']), ('Purang Abolmaesumi', ['Professor; Associate Head, Research'])]
    assert F.parse(ECE_2023)[0] == 'ubc_ece_tablepress'


def test_stat_php_table_2016_drops_adviser_rows():
    rows = F.ubc_stat_any(STAT_2016)
    assert pairs(rows) == [('Alexandre Bouchard-Côté', ['Assistant Professor'])]
    assert rows[0]['division'] == 'Faculty'


def test_stat_directory_table_2018_and_2022_caption_or_heading():
    assert pairs(F.ubc_stat_any(STAT_2018)) == [('Marie Auger-Méthé', ['Assistant Professor']), ('Alexandre Bouchard-Côté', ['Associate Professor'])]
    rows = F.ubc_stat_any(STAT_2022)
    assert pairs(rows) == [('Marie Auger-Méthé', ['Assistant Professor, CRC Tier 2']), ('Ben Bloem-Reddy', ['Assistant Professor'])]
    assert rows[0]['division'] == 'Faculty'


def test_stat_cards_2025_keeps_groups_and_drops_cards_without_a_rank():
    rows = F.ubc_stat_any(STAT_2025)
    assert [(r['name_listed'], r['division']) for r in rows][-1] == ('Example Emerita', 'Emeritus Faculty')
    assert all(r['titles'][0] for r in rows) and 'Example Late' not in str(rows)
    assert rows[0]['name_listed'] == 'Marie Auger-Méthé' and rows[0]['titles'] == ['Associate Professor, CRC Tier 2']
    assert F.parse(STAT_2025)[0] == 'ubc_stat_cards'


def test_slais_tables_2016_and_2018_find_rank_among_degree_and_office_lines():
    assert pairs(F.ubc_ischool_any(SLAIS_2016)) == [('Richard Arias-Hernandez', ['Lecturer']), ('Caroline Haythornthwaite', ['Professor'])]
    assert pairs(F.ubc_ischool_any(SLAIS_2018)) == [('Muhammad Abdul-Mageed', ['Assistant Professor']), ('Richard Arias-Hernandez', ['Instructor'])]


def test_ischool_profile_cct_2021_joins_given_and_family_names():
    assert pairs(F.ubc_ischool_any(ISCHOOL_2021)) == [('Muhammad Abdul-Mageed', ['Assistant Professor']), ('Rick Kopak', ['Associate Professor of Teaching'])]


def test_ischool_profile_cards_2023_keep_printed_title_line():
    rows = F.ubc_ischool_any(ISCHOOL_2023)
    assert pairs(rows) == [('Eric Meyers', ['Associate Professor | Doctoral Studies Committee Chair']), ('Erik Kwakkel', ['Professor | Director'])]
    assert [r['division'] for r in rows] == ['full-time-faculty', 'emeriti']
    assert not F.is_paged(ISCHOOL_2023)


def test_cmps_directory_keeps_faculty_groups_and_prints_disciplines_as_division():
    rows = F.ubc_cmps_directory(CMPS_2021)
    assert pairs(rows) == [('Jeff Andrews', ['Assistant Professor']), ('Jeewon Yoo', ['Sessional Instructor'])]
    assert rows[0]['division'] == 'Data Science, Mathematics, Statistics'
    assert 'mailto' not in str(rows)


def test_cmps_directory_2024_wraps_the_text_in_profile_info_and_drops_staff():
    rows = F.ubc_cmps_directory(CMPS_2024)
    assert pairs(rows) == [('Ifeoma Adaji', ['Assistant Professor'])]
    assert rows[0]['division'] == 'Computer Science'
    assert F.parse(CMPS_2024)[0] == 'ubc_cmps_directory'
    assert not F.is_paged(CMPS_2024)


def test_names_are_quoted_as_printed_middle_initials_and_credentials():
    cct = ('<div class="profile-cct-shell"><h2 class="fn n"><a href="/profile/x"><span class="first text-shell"><span class="given-name">Eric</span></span>'
           '<span class="middle text-shell"><span class="additional-name"> </span><span id="middle">M.</span></span>'
           '<span class="last text-shell"><span class="family-name">Meyers</span></span></a></h2><div class="position"><span class="role">Associate Professor</span></div></div>')
    assert F.ubc_ischool_any(cct)[0]['name_listed'] == 'Eric M. Meyers'
    cm = ('<div class="element-item transition faculty computerscience"><strong><a href="https://cmps.ok.ubc.ca/about/contact/m/"> Mostafa Mohamed<span>, PhD</span></a></strong>'
          ' | Lecturer | Computer Science | </div>')
    e = F.ubc_cmps_directory(cm)[0]
    assert (e['name_listed'], e['quote_parts'][0]) == ('Mostafa Mohamed', 'Mostafa Mohamed, PhD')


CS_LANDING_2016H2 = '''<table class="views-table cols-4"> <caption>Faculty</caption> <tbody> <tr class="odd views-row-first"> <td class="views-field views-field-title" > <a href="/people/donald-acton">Donald Acton</a> </td> <td class="views-field views-field-field-person-job-title-value" > Senior Instructor </td> </tr> </tbody> </table> <table class="views-table cols-4"> <caption>Admin Staff</caption> <tbody> <tr class="odd views-row-first"> <td class="views-field views-field-field-person-job-title-value" > Career Planning and Placement Coordinator </td> <td class="views-field views-field-title" > <a href="/people/diane-johnson">Diane Johnson</a> </td> </tr> </tbody> </table>'''


def test_ubc_cs_people_landing_drops_staff_tables():
    rows = F.FORMATS['ubc_cs_people_landing'][0](CS_LANDING_2016H2)
    assert pairs(rows) == [('Donald Acton', ['Senior Instructor'])]

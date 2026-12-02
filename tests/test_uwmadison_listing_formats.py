import listing_formats as F


STAT = '''
<h2 class="pane-title"> Department </h2>
<table class="views-table cols-7"><thead><tr><th class="views-field views-field-field-lastname">Last Name</th></tr></thead>
<tbody>
<tr class="odd"><td class="views-field views-field-field-lastname"> Wahba </td><td class="views-field views-field-field-firstname"> Grace </td>
<td class="views-field views-field-field-phone"> 2-3620 </td><td class="views-field views-field-field-room"> 1235B </td>
<td class="views-field views-field-field-link"><a href="http://www.stat.wisc.edu/%7Ewahba/" rel="nofollow">link</a></td></tr>
</tbody></table>
<h2 class="pane-title"> Emeritus </h2>
<table class="views-table cols-7"><thead><tr><th class="views-field views-field-field-lastname">Last Name</th></tr></thead>
<tbody>
<tr class="odd"><td class="views-field views-field-field-lastname"> Box </td><td class="views-field views-field-field-firstname"> George </td>
<td class="views-field views-field-field-link"></td></tr>
</tbody></table>
<h2 class="pane-title"> Events </h2>
<table class="views-table"><tbody><tr><td class="views-field views-field-field-lastname"> Nobody </td></tr></tbody></table>
'''

ENGR = '''
<h3 class="listing">Department Chair</h3><div class="profileDisplay">
<a href="/ece/Faculty/Booske_John/"><img class="profilePicture" src="x.jpg" /></a>
<div class="profileText"><h3 class="display"><a class="display" href="/ece/Faculty/Booske_John/">John Booske</a></h3><br>
<p class="title">Bluemke Professor, Vilas Distinguished Achievement Professor</p>
<div class="profileSubText"><p><b>Contact:</b> <a href="mailto:x@wisc.edu">x@wisc.edu</a>, (608) 262-3618</p></div></div></div>
<h3 class="listing">Emeritus Faculty</h3><div class="profileDisplay">
<div class="profileText"><h3 class="display"><a class="display" href="/ece/Faculty/Old_Person/">Old Person</a></h3><br><p class="title"></p></div></div>
'''


def test_stat_directory_uses_group_as_title_and_drops_contacts():
    rows = F.uwmadison_stat_directory(STAT)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('Wahba, Grace', ['Faculty'], 'Faculty'), ('Box, George', ['Emeritus'], 'Emeritus')]
    assert rows[0]['homepage'] == 'http://www.stat.wisc.edu/%7Ewahba/'
    assert 'phone' not in str(rows) and '1235B' not in str(rows)
    assert F.parse(STAT)[0] == 'uwmadison_stat_directory'


def test_engr_directory_keeps_title_group_and_profile():
    rows = F.uwmadison_engr_directory(ENGR)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('John Booske', ['Bluemke Professor, Vilas Distinguished Achievement Professor'], 'Department Chair'),
        ('Old Person', ['Emeritus Faculty'], 'Emeritus Faculty')]
    assert rows[0]['profile'] == '/ece/Faculty/Booske_John/'
    assert 'wisc.edu' not in str(rows) and '262-3618' not in str(rows)


SLIS = '''
<h1>Faculty and Teaching Staff</h1>
<p><a href="faculty-besant.htm"><strong>Michele Besant</strong></a><br />
Senior Special Librarian / Associate Director<br />
4191A, Helen C. White Hall<br />
(608) 263-2963<br />
mbesant at library.wisc.edu</p>
<p><strong></strong><a href="faculty-skim.htm"><strong>Kyung-Sun "Sunny" Kim</strong> </a><br />
Professor<br />
4232 Helen C. White Hall</p>
<h1>Administrative Staff</h1>
<p><strong>Some Staff</strong><br />Administrator<br />Office</p>
'''


def test_slis_paragraphs_stop_at_next_section_and_drop_contacts():
    rows = F.uwmadison_slis_paragraphs(SLIS)
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Michele Besant', ['Senior Special Librarian / Associate Director']), ('Kyung-Sun "Sunny" Kim', ['Professor'])]
    assert 'wisc.edu' not in str(rows) and '263-2963' not in str(rows)
    assert F.parse(SLIS)[0] == 'uwmadison_slis_paragraphs'


ISCHOOL = '''
<div class="uw-column uw-row-header"><h2>Faculty &amp; Teaching Staff</h2></div>
<div class="faculty-member column small-12 medium-4"><div class="faculty-member-content">
<h3><a href="https://ischool.wisc.edu/blog/staff/arnott-smith-catherine/"> Catherine Arnott Smith </a></h3>
<p>Professor; Discovery Fellow, Wisconsin Institutes for Discovery</p><p><a href="mailto:c@wisc.edu">c@wisc.edu</a></p></div></div>
<h2>Affiliate Faculty</h2>
<div class="faculty-member column"><div class="faculty-member-content"><h3><a href="/blog/staff/desai-anuj/"> Anuj Desai </a></h3><p>Professor, Law School</p></div></div>
<h2>Administrative Staff</h2>
<div class="faculty-member column"><div class="faculty-member-content"><h3><a href="/blog/staff/x/"> Some Admin </a></h3><p>Business Manager</p></div></div>
<h2>PhD Students &amp; Candidates</h2>
<div class="faculty-member column"><div class="faculty-member-content"><h3><a href="/blog/staff/y/"> A Student </a></h3><p>PhD Candidate</p></div></div>
'''


def test_ischool_members_keep_only_faculty_groups():
    rows = F.uwmadison_ischool_members(ISCHOOL)
    assert [(r['name_listed'], r['division']) for r in rows] == [
        ('Catherine Arnott Smith', 'Faculty & Teaching Staff'), ('Anuj Desai', 'Affiliate Faculty')]
    assert 'wisc.edu"' not in str(rows) and 'c@wisc.edu' not in str(rows)
    assert F.parse(ISCHOOL)[0] == 'uwmadison_ischool_members'


ISCHOOL_2025 = '''
<h2>Faculty &amp; Teaching Staff</h2>
<div class="faculty-member column small-12 medium-3"><div class="faculty-member-content">
<h3 class="faculty-name"><a href="https://ischool.wisc.edu/staff/rader-emilee/"> Emilee Rader </a></h3>
<p class="position-title"><span class="screen-reader-text">Position title: </span>Associate Professor</p>
<p><span class="screen-reader-text">Email: </span><a href="mailto:r@wisc.edu">r@wisc.edu</a></p></div></div>
<h2 class="uw-accordion-header">
 Emeritus Faculty </h2>
<div class="uw-accordion-panel"><div class="uw-accordion-panel-inner"><p><strong>John Boll</strong><br />
Professor Emeritus</p>
<p style="font-weight: 400"><strong>Allison Kaplan<br />
</strong>Distinguished Faculty Associate Emeritus</p></div></div>
'''


def test_ischool_2023_cards_use_position_title_and_emeritus_accordion():
    rows = F.uwmadison_ischool_members(ISCHOOL_2025)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('Emilee Rader', ['Associate Professor'], 'Faculty & Teaching Staff'),
        ('John Boll', ['Professor Emeritus'], 'Emeritus Faculty'),
        ('Allison Kaplan', ['Distinguished Faculty Associate Emeritus'], 'Emeritus Faculty')]


CS_OLD = '''
<h1 id="page-title"> Full-Time Faculty </h1>
<div class="people-list"> <ul> <li class="views-row views-row-1"> 
<div class="views-field views-field-picture"><a href="/people/akella"><img src="x.jpg" /></a></div>
<div class="views-field views-field-field-full-name"> <div class="field-content"><a href="/people/akella">Aditya Akella</a></div> </div>
<div class="views-field views-field-field-title"> <div class="field-content">Professor</div> </div>
<div class="views-field views-field-mail"> <span class="field-content"><a href="mailto:akella@cs.wisc.edu">akella@cs.wisc.edu</a></span> </div>
<div class="views-field views-field-field-office-phone"> <div class="field-content">Phone: (608) 890-0122</div> </div></li>
<li class="views-row views-row-2"><div class="views-field views-field-field-full-name"><div class="field-content"><a href="/people/x">No Title</a></div></div></li>
</ul></div>
'''


def test_cs_people_list_keeps_name_title_and_drops_contacts():
    rows = F.uwmadison_cs_people_list(CS_OLD)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [('Aditya Akella', ['Professor'], 'Full-Time Faculty'), ('No Title', ['Full-Time Faculty'], 'Full-Time Faculty')]
    assert 'wisc.edu' not in str(rows) and '890-0122' not in str(rows)
    assert F.parse(CS_OLD)[0] == 'uwmadison_cs_people_list'


def test_cs_any_reads_both_platforms():
    wp = ISCHOOL.replace('Faculty &amp; Teaching Staff', 'all faculty')
    assert [r['name_listed'] for r in F.uwmadison_cs_any(CS_OLD)] == ['Aditya Akella', 'No Title']
    assert [r['name_listed'] for r in F.uwmadison_cs_any(wp)][0] == 'Catherine Arnott Smith'


CS_EMERITUS = '''
<h1 id="page-title"> Emeritus Faculty </h1>
<div class="people-list"> <ul> <li class="views-row views-row-1">
<div class="views-field views-field-field-full-name"><div class="field-content"><a href="/people/x">Some Emeritus</a></div></div>
<div class="views-field views-field-mail"><span class="field-content"><a href="mailto:x@cs.wisc.edu">x@cs.wisc.edu</a></span></div></li></ul></div>
'''


def test_cs_pages_without_titles_use_the_page_heading():
    rows = F.uwmadison_cs_people_list(CS_EMERITUS)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Some Emeritus', ['Emeritus Faculty'])]


def test_info_and_stat_readers_cover_both_platforms():
    assert F.uwmadison_info_any(SLIS)[0]['name_listed'] == 'Michele Besant'
    assert F.uwmadison_info_any(ISCHOOL)[0]['name_listed'] == 'Catherine Arnott Smith'
    assert F.uwmadison_stat_any(STAT)[0]['name_listed'] == 'Wahba, Grace'
    assert F.uwmadison_stat_any(ISCHOOL_2025)[0]['name_listed'] == 'Emilee Rader'

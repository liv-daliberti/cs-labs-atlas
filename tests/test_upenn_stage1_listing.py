import listing_formats as F

# Excerpt of the stored 2016-06-21 Wayback capture of www.cis.upenn.edu/about-people/index.php (three entries, markup unchanged).
CIS_2016 = '''<h1>CIS Faculty</h1><table width="510" border="0" cellpadding="5">
   <tr><td width="100" valign="middle" bgcolor="#FFFFFF"><img src="../images/about-people/faculty-alur.jpg" width="100" height="100" /></td>
     <td width="388" valign="middle" bgcolor="#FFFFFF"><strong><a name="lettera" id="lettera"></a>Name:</strong> Rajeev Alur, Zisman Family Professor, CIS <br />
       <strong>Research Area(s): </strong>Theory:  Algorithms and Complexity<br />
       <strong>Affiliation:</strong> Primary Faculty<br />            <strong>Office:</strong> 609 Levine Hall | <strong>Phone:</strong> 215-573-7483<br />
       <a href="mailto:alur@cis.upenn.edu">Email</a>| <a href="http://www.cis.upenn.edu/~alur/home.html" target="_blank">Website</a> | <a href="http://www.seas.upenn.edu/directory/profile.php?ID=2" target="_blank">View Profile</a><br /></td></tr>
   <tr><td valign="middle"><img src="x.jpg" /></td>
     <td valign="middle" bgcolor="#FFFFFF"><p><strong>Name:</strong> Arvind Bhusnurmath, Lecturer, CIS<br />
       <strong>Office: </strong>268 Levine Hall | <strong>Affiliation: </strong> Academic Support Staff<br /><a href="mailto:b@seas.upenn.edu">Email</a></p></td></tr>
   <tr><td valign="middle"><img src="y.jpg" /></td>
     <td valign="middle" bgcolor="#FFFFFF"><strong>Name:</strong> Aaron Roth, Raj and Neera Singh Assistant Professor<br /><strong>Affiliation:</strong> Primary Faculty<br /></td></tr></table>'''


def test_upenn_about_people_names_titles_and_website():
    rows = F.upenn_about_people(CIS_2016)
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Rajeev Alur', ['Zisman Family Professor, CIS']),
        ('Arvind Bhusnurmath', ['Lecturer, CIS']),
        ('Aaron Roth', ['Raj and Neera Singh Assistant Professor'])]
    assert rows[0]['homepage'] == 'http://www.cis.upenn.edu/~alur/home.html'
    assert rows[1]['homepage'] is None
    assert all('Levine' not in ' '.join(r['titles']) and '215' not in ' '.join(r['titles']) for r in rows)


def test_upenn_about_people_is_registered_by_name_only():
    assert 'upenn_about_people' in F.FORMATS
    assert F.parse('<html><body>no people here</body></html>')[0] != 'upenn_about_people'


# Excerpt of the stored 2020-11-08 Wayback capture of directory.seas.upenn.edu/computer-and-information-science/ (two cards, markup unchanged).
SEAS_DIR_2020 = '''<section class="StaffList"><div class="container"><div class="row">
<div class="col-12 SingleStaffList d-md-flex ft-A  ft-cis  ft-tenure-track"><div class="StaffListPhoto"><a href="https://directory.seas.upenn.edu/shivani-agarwal/"><img src="a.jpg" alt="Shivani Agarwal"></a></div>
 <div class="StaffListMeta"><div class="StaffListName"><a href="https://directory.seas.upenn.edu/shivani-agarwal/">
	 			Shivani Agarwal	 		</a></div>
 	<div class="StaffListTitles"><div class="d-none">Associate Professor</div><div>Rachleff Family Associate Professor</div><div>Computer and Information Science</div></div>
 	<div class="StaffListSpecialTitle"></div><div class="StaffListSocial"><ul><li><a href="mailto:ashivani@cis.upenn.edu"></a></li></ul></div></div></div>
<div class="col-12 SingleStaffList d-md-flex ft-S  ft-cis  ft-adjunct"><div class="StaffListMeta"><div class="StaffListName"><a href="https://directory.seas.upenn.edu/stella-yu/">Stella Yu</a></div>
 	<div class="StaffListTitles"><div>Adjunct Assistant Professor</div><div>Computer and Information Science</div></div></div></div></div></div></section>'''


def test_upenn_seas_directory_cards_keep_titles_type_and_profile():
    rows = F.upenn_seas_directory(SEAS_DIR_2020)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('Shivani Agarwal', ['Associate Professor', 'Rachleff Family Associate Professor', 'Computer and Information Science'], 'tenure-track'),
        ('Stella Yu', ['Adjunct Assistant Professor', 'Computer and Information Science'], 'adjunct')]
    assert rows[0]['profile'] == 'https://directory.seas.upenn.edu/shivani-agarwal/'
    assert all('@' not in ' '.join(r['titles']) for r in rows)


# Excerpt of the stored 2020-05-27 Wayback capture of www.seas.upenn.edu/directory/departments.php?departments=Computer%20and%20Information%20Science%20(CIS).
SEAS_PHP_2020 = '''<script>var names = ['Zdancewic- Stephan A. ','No Member'];</script><h2>Computer and Information Science (CIS)</h2><h2 id="A">A</h2><hr />
<div><div><a href="profile.php?ID=227"><img src="a.jpg" alt="Shivani Agarwal" width="90" height="90"></a></div>
<table><tr><td><strong>Shivani Agarwal</strong></td></tr><tr><td>Rachleff Family Associate Professor</td></tr><tr><td><!-- Departments -->Computer and Information Science (CIS)</td></tr><tr><td><a href="profile.php?ID=227">View Profile</a> | <a href="mailto:ashivani@seas.upenn.edu">Email</a> | <a href="#TOP">Back to the top</a></td></tr></table></div><hr>
<div><div><a href="profile.php?ID=2"><img src="b.jpg" alt="Rajeev Alur" width="90" height="90"></a></div>
<table><tr><td><strong>Rajeev Alur</strong></td></tr><tr><td>Zisman Family Professor</td></tr><tr><td><!-- Departments -->Computer and Information Science (CIS)</td></tr><tr><td><a href="profile.php?ID=2">View Profile</a> | <a href="mailto:alur@cis.upenn.edu">Email</a></td></tr></table></div><hr>'''


def test_upenn_seas_directory_php_tables():
    rows = F.upenn_seas_directory_php(SEAS_PHP_2020)
    assert [(r['name_listed'], r['titles'], r['profile']) for r in rows] == [
        ('Shivani Agarwal', ['Rachleff Family Associate Professor', 'Computer and Information Science (CIS)'], 'profile.php?ID=227'),
        ('Rajeev Alur', ['Zisman Family Professor', 'Computer and Information Science (CIS)'], 'profile.php?ID=2')]

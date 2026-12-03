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

"""Simon Fraser University listing formats. Fixtures are entries cut from real stored Wayback captures: CS www.sfu.ca/computing/people/faculty.html (20160605, 20200503,
20240523) and www.sfu.ca/fas/computing/people/faculty.html (20250624), ENSC www.ensc.sfu.ca/people/faculty/ (20160627) and www.sfu.ca/fas/schools/engineering-science/faculty/ (20241101), STAT www.stat.sfu.ca/people/faculty.html
(20160522, 20200812) and www.sfu.ca/stat-actsci/department/faculty/faculty-regular.html (20240725), SIAT www.sfu.ca/siat/people/faculty.html (20160531) and
research-faculty.html (20200511, 20240416). Contact lines are stripped; e-mail addresses are replaced by person@sfu.ca."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

CS2016 = '<html><body><div class="text"><h4>Greg Baker, SENIOR LECTURER</h4>\n<p><b>Area:</b> Instruction<br/>\n</p>\n<p><a href="/computing/people/faculty/gregbaker.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://www.cs.sfu.ca/~ggbaker/">Home Page</a></p>\n</div><div class="text"><h4>Petra Berenbrink, PROFESSOR</h4>\n<p><b>Area:</b> Probabilistic methods; Randomized algorithms; Analysis of dynamic processes<br/>\n</p>\n<p><a href="/computing/people/faculty/petraberenbrink.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://www.cs.sfu.ca/~petra/">Home Page</a></p>\n</div><div class="text"><h4>Andrei Bulatov, Professor</h4>\n<p><b>Area:</b> Constraint Satisfaction, Complexity of Computation<br/>\n</p>\n<p><a href="/computing/people/faculty/andreibulatov.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://www.cs.sfu.ca/~abulatov/">Home Page</a></p>\n</div></body></html>'

CS2020 = '<html><body><div class="text"><h4>Yagiz Aksoy, Assistant Professor</h4>\n<p><b>Area:</b> Computational photography, computer graphics, computer vision and deep learning<br/>\n</p>\n<p><a href="/computing/people/faculty/yagizaksoy.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://people.inf.ethz.ch/aksoyy/">Home Page</a></p>\n</div><div class="text"><h4>Brad Bart, SENIOR LECTURER<b> </b><br/>\nAssociate Director, Administration<br/>\n</h4>\n<p><b>Area:</b> Instruction<br/>\n</p>\n<p><a href="/computing/people/faculty/bradleybart.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://www.cs.sfu.ca/~bbart/">Home Page</a></p>\n</div><div class="text"><h4>Angel Chang, Assistant Professor\xa0</h4>\n<p><b>Area:</b>\xa0Natural Language Processing, Artificial Intelligence, Computer Graphics, Computer Vision<a href="http://www.cs.sfu.ca/people/Faculty/Profile/haoz.html"></a></p>\n<p><a href="/computing/people/faculty/angelchang.html">Profile &amp; Contact Information\xa0</a>\xa0| \xa0Home Page</p>\n</div></body></html>'

CS2024 = '<html><body><div class="text"><h4>Yagiz Aksoy, Assistant Professor</h4>\n<p><b>Area:</b> Computational photography, computer graphics, computer vision and deep learning<br/>\n</p>\n<p><a href="/computing/people/faculty/yagizaksoy.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="http://yaksoy.github.io/">Home Page</a></p>\n</div><div class="text"><h4>Saba Alimadadi, Assistant Professor</h4>\n<p><b>Area:</b>\xa0Software engineering</p>\n<p><a href="/computing/people/faculty/sabaalimadadi.html">Profile &amp; Contact Information</a>\xa0 | \xa0<a href="/computing/people/faculty/sabaalimadadi.html">Home Page</a></p>\n</div><div class="text"><h4>Ouldooz Baghban Karimi, Lecturer<br/>\n<b>Chair, Computing Science Diversity Committee</b></h4>\n<p><b>Area: </b>Data &amp; Networks</p>\n<p><a href="/computing/people/faculty/ouldoozbaghbankarimi.html">Profile &amp; Contact Information</a>\xa0 |\xa0 <a target="_blank"></a><a target="_blank"></a><a href="https://www.cs.sfu.ca/~oba2" target="_blank">Home Page</a></p>\n</div></body></html>'

ENSC2016 = '<html><body><table><tr><td colspan="2">\n<font face="arial, helvetica, sans-serif" size="+1">\nFaculty\n</font>\n</td></tr><tr><td align="left" valign="top"><img align="left" border="1" height="63" hspace="10" src="/images/faculty/thumb/beg.gif" width="42"/></td>\n<td align="left" valign="top"><font face="arial, helvetica, sans-serif" size="-1"><a href="/people/faculty/mfbeg/">Mirza Faisal Beg</a><br/>\nComputational anatomy, tools for segmentation and shape analysis in medical images, high-performance computation methods in medical imaging.\n</font><br clear="all"/><br/></td></tr><tr><td align="left" valign="top"><img align="left" border="1" height="63" hspace="10" src="/images/faculty/thumb/bird.jpg" width="42"/></td>\n<td align="left" valign="top"><font face="arial, helvetica, sans-serif" size="-1"><a href="/people/faculty/bird.html">John S. Bird</a><br/>\nStatistical signal processing, system performance analysis, underwater\nacoustics and optics, radar, sonar and communications applications.\n</font><br clear="all"/><br/></td></tr><tr><td colspan="2">\n<font face="arial, helvetica, sans-serif" size="+1">\nProfessor Emeritus \n</font>\n</td></tr><tr><td align="left" valign="top"><img align="left" border="1" height="63" hspace="10" src="/images/faculty/thumb/dill.jpg" width="42"/></td>\n<td align="left" valign="top"><font face="arial, helvetica, sans-serif" size="-1"><a href="/people/faculty/dill.html">John C. Dill</a><br/>\nInformation Visualization, Visual Analytics, Human-computer Interfaces.\n</font><br clear="all"/><br/></td></tr><tr><td align="left" valign="top"><img align="left" border="1" height="63" hspace="10" src="/images/faculty/thumb/gruver.jpg" width="42"/></td>\n<td align="left" valign="top"><font face="arial, helvetica, sans-serif" size="-1"><a href="/people/faculty/gruver.html">William A. Gruver</a><br/>\nIntelligent distributed systems, manufacturing automation, robotic systems, vision and sensing.\n</font><br clear="all"/><br/></td></tr></table></body></html>'

ENSC2024 = '<html><body><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/schools/engineering-science/faculty/faculty-members/michael-adachi.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/schools/engineering-science/faculty/faculty-members/michael-adachi.img.-1838403280.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/schools/engineering-science/faculty/faculty-members/michael-adachi.html">Adachi , Michael</a>\n<span class="position">Associate Professor </span>\n<a arial-label="office" class="faculty-profile-icon office" href="https://roomfinder.sfu.ca/apps/sfuroomfinder_web/?q=ASB%208843" target="_blank" title="office"><span>ASB 8843</span></a>\n</div>\n</div><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/schools/engineering-science/faculty/faculty-members/ivan-bajic.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/schools/engineering-science/faculty/faculty-members/ivan-bajic.img.-291589711.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/schools/engineering-science/faculty/faculty-members/ivan-bajic.html">Bajic, Ivan</a>\n<span class="position">Professor</span>\n<a arial-label="office" class="faculty-profile-icon office" href="https://roomfinder.sfu.ca/apps/sfuroomfinder_web/?q=ASB%209823" target="_blank" title="office"><span>ASB 9823</span></a>\n</div>\n</div><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/schools/engineering-science/faculty/faculty-members/faisal-beg.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/schools/engineering-science/faculty/faculty-members/faisal-beg.img.-852299835.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/schools/engineering-science/faculty/faculty-members/faisal-beg.html">Beg, Faisal</a>\n<span class="position">Professor</span>\n<a arial-label="office" class="faculty-profile-icon office" href="https://roomfinder.sfu.ca/apps/sfuroomfinder_web/?q=ASB%208857" target="_blank" title="office"><span>ASB 8857</span></a>\n</div>\n</div></body></html>'

STAT2016 = '<html><body><table><tr><th>Faculty</th>\n<th>Area of Research</th>\n<th>E-mail address</th>\n</tr><tr><td><a href="http://www.sfu.ca/people/raltman" target="_blank">Altman, Rachel</a></td>\n<td>Correlated Discrete Data and Latent Variable Models</td>\n<td>person@sfu.ca</td>\n</tr><tr><td><a href="http://www.stat.sfu.ca/%7Edbingham/" target="_blank">Bingham, Derek</a></td>\n<td>Design of experiments, industrial statistics, Bayesian methods</td>\n<td>person@sfu.ca</td>\n</tr><tr><td><a href="http://www.lukebornn.com" target="_blank">Bornn, Luke</a></td>\n<td>Spatial and spatio-temporal modelling. Monte Carlo methods and statistical computing. Environmetrics. Statistics in sport.</td>\n<td>person@sfu.ca</td>\n</tr></table></body></html>'

STAT2020 = '<html><body><table><tr><th width="150"><h3>Faculty</h3>\n</th>\n<th><h3>Area of Research</h3>\n</th>\n<th><h3>E-mail address</h3>\n</th>\n</tr><tr><td width="150"><a target="_blank"></a><a href="http://www.sfu.ca/people/raltman/home.html">Altman, Rachel</a></td>\n<td>Latent variable models (e.g., hidden Markov models, mixed models), survival time methods</td>\n<td width="200">person@sfu.ca</td>\n</tr><tr><td width="150"><a href="http://www.sfu.ca/~jbegin/">Bégin, Jean-François</a></td>\n<td>Financial modelling, risk management, financial econometrics, filtering methods, credit risk, option pricing</td>\n<td>person@sfu.ca</td>\n</tr></table><table><tr><th>NAME</th>\n<th>EMAIL</th>\n<th>PHONE</th>\n<th>OFFICE</th>\n</tr><tr><td>Niemi, Jarod</td>\n<td>person@sfu.ca</td>\n<td>n/a</td>\n<td>BDH</td>\n</tr><tr><td>Yang, Jingyu</td>\n<td>person@sfu.ca</td>\n<td>n/a</td>\n<td>K10564</td>\n</tr></table></body></html>'

STAT2024 = '<html><body><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/stat-actsci/department/profiles/rachelm.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/stat-actsci/department/profiles/rachelm.img.-1823308155.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/stat-actsci/department/profiles/rachelm.html">Altman, Rachel</a>\n<span class="position">Associate Professor</span>\n<a arial-label="office" class="faculty-profile-icon office" href="" target="_blank" title="office"><span></span></a>\n</div>\n</div><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/stat-actsci/department/profiles/dbingham.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/stat-actsci/department/profiles/dbingham.img.2049814571.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/stat-actsci/department/profiles/dbingham.html">Bingham, Derek</a>\n<span class="position">Professor</span>\n<a arial-label="office" class="faculty-profile-icon office" href="" target="_blank" title="office"><span></span></a>\n</div>\n</div><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/stat-actsci/department/profiles/jean-francois-begin.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/stat-actsci/department/profiles/jean-francois-begin.img.911634125.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/stat-actsci/department/profiles/jean-francois-begin.html">Bégin, Jean-François</a>\n<span class="position">Assistant Professor</span>\n<a arial-label="office" class="faculty-profile-icon office" href="" target="_blank" title="office"><span></span></a>\n</div>\n</div></body></html>'

SIAT2016 = '<html><body><h1>Faculty</h1><ul class="custom isotope"><li>\n<a href="/siat/people/faculty/gabriela-aceves-sepulveda.html"><img src="/content/dam/sfu/siat/profilephotos/faculty/Gabriela Aceves-Sepúlveda.jpg"/></a>\n<div class="profile">\n<p>\n<a href="/siat/people/faculty/gabriela-aceves-sepulveda.html"><strong>Gabriela Aceves-Sepulveda</strong></a><br/>\nAssistant Professor<br/>\nOffice: 2819<br/>\n</p>\n</div>\n</li><li>\n<a href="/siat/people/faculty/alissa-antle.html"><img src="/content/dam/sfu/siat/profilephotos/faculty/Alissa Antle.jpg"/></a>\n<div class="profile">\n<p>\n<a href="/siat/people/faculty/alissa-antle.html"><strong>Alissa Antle</strong></a><br/>\nProfessor<br/>\nOffice: 2832<br/>\n</p>\n</div>\n</li><li>\n<a href="/siat/people/faculty/lyn-bartram.html"><img src="/content/dam/sfu/siat/profilephotos/faculty/Lyn Bartram.jpg"/></a>\n<div class="profile">\n<p>\n<a href="/siat/people/faculty/lyn-bartram.html"><strong>Lyn Bartram</strong></a><br/>\nAssociate Professor, Graduate Chair<br/>\nOffice: 2759<br/>\n</p>\n</div>\n</li></ul></body></html>'

SIAT2020 = '<html><body><h1>Research faculty</h1><div class="profile-item">\n<a class="profile-item-link" href="/siat/people/research-faculty/gabriela-aceves-sepulveda.html">\n<div class="profile-item-image">\n<img alt="Gabriela Aceves-Sepulveda" src="/content/dam/sfu/siat/People/Research_Faculty/Gabriela_Aceves-Sepulveda.jpg"/>\n</div>\n<h2 class="profile-item-info-name">Gabriela Aceves-Sepulveda</h2>\n</a>\n<div class="profile-item-info">\n<h3 class="profile-item-info-position">Assistant Professor</h3>\n<ul class="profile-item-info-contact">\n<li><strong>Office:</strong> Room 2816, <a href="http://www.sfu.ca/campuses/surrey.html">SFU Surrey Campus</a></li>\n</ul>\n</div>\n</div><div class="profile-item">\n<a class="profile-item-link" href="/siat/people/research-faculty/alissa-antle.html">\n<div class="profile-item-image">\n<img alt="Alissa N. Antle" src="/content/dam/sfu/siat/People/Research_Faculty/Alissa_Antle.jpg"/>\n</div>\n<h2 class="profile-item-info-name">Alissa N. Antle</h2>\n</a>\n<div class="profile-item-info">\n<h3 class="profile-item-info-position">Professor</h3>\n<ul class="profile-item-info-contact">\n<li><strong>Office:</strong> Room 2832, <a href="http://www.sfu.ca/campuses/surrey.html">SFU Surrey Campus</a></li>\n</ul>\n</div>\n</div><div class="profile-item">\n<a class="profile-item-link" href="/siat/people/research-faculty/lyn-bartram.html">\n<div class="profile-item-image">\n<img alt="Lyn Bartram" src="/content/dam/sfu/siat/People/Research_Faculty/Lyn_Bartram.jpg"/>\n</div>\n<h2 class="profile-item-info-name">Lyn Bartram</h2>\n</a>\n<div class="profile-item-info">\n<h3 class="profile-item-info-position">Professor</h3>\n<ul class="profile-item-info-contact">\n<li><strong>Office:</strong> Room 2830, <a href="http://www.sfu.ca/campuses/surrey.html">SFU Surrey Campus</a></li>\n</ul>\n</div>\n</div></body></html>'

SIAT2024 = '<html><body><h1>Research faculty</h1><div class="text parbase section">\n<div class="">\n<h3><a href="/siat/people/research-faculty/gabriela-aceves-sepulveda.html">Gabriela Aceves-Sepulveda</a></h3>\n<h5>Associate Professor</h5>\n<p>\nOffice: Room 2819, SFU Surrey</p>\n</div></div><div class="text parbase section">\n<div class="">\n<h3><a href="/siat/people/research-faculty/alissa-antle.html">Alissa Antle</a></h3>\n<h5>Professor</h5>\n<p>\nOffice: Room 2832, SFU Surrey</p>\n</div></div><div class="text parbase section">\n<div class="">\n<h3><a href="/siat/people/research-faculty/sheelagh-carpendale.html">Sheelagh Carpendale</a></h3>\n<h5>Associate member</h5>\n<p>\nOffice:\xa09233 TASC 1, SFU Burnaby Campus</p>\n</div></div></body></html>'

def test_cs2016():
    rows = F.sfu_cs_text_h4(CS2016)
    assert [r['name_listed'] for r in rows] == ['Greg Baker', 'Petra Berenbrink', 'Andrei Bulatov']
    assert [r['titles'] for r in rows] == [['SENIOR LECTURER'], ['PROFESSOR'], ['Professor']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_cs_text_h4'][1].search(CS2016)

def test_cs2020():
    rows = F.sfu_cs_text_h4(CS2020)
    assert [r['name_listed'] for r in rows] == ['Yagiz Aksoy', 'Brad Bart', 'Angel Chang']
    assert [r['titles'] for r in rows] == [['Assistant Professor'], ['SENIOR LECTURER Associate Director, Administration'], ['Assistant Professor']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_cs_text_h4'][1].search(CS2020)

def test_cs2024():
    rows = F.sfu_cs_text_h4(CS2024)
    assert [r['name_listed'] for r in rows] == ['Yagiz Aksoy', 'Saba Alimadadi', 'Ouldooz Baghban Karimi']
    assert [r['titles'] for r in rows] == [['Assistant Professor'], ['Assistant Professor'], ['Lecturer Chair, Computing Science Diversity Committee']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_cs_text_h4'][1].search(CS2024)

def test_ensc2016():
    rows = F.sfu_ensc_any(ENSC2016)
    assert [r['name_listed'] for r in rows] == ['Mirza Faisal Beg', 'John S. Bird', 'John C. Dill', 'William A. Gruver']
    assert [r['titles'] for r in rows] == [['Faculty'], ['Faculty'], ['Professor Emeritus'], ['Professor Emeritus']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_ensc_any'][1].search(ENSC2016)

def test_ensc2024():
    rows = F.sfu_ensc_any(ENSC2024)
    assert [r['name_listed'] for r in rows] == ['Adachi , Michael', 'Bajic, Ivan', 'Beg, Faisal']
    assert [r['titles'] for r in rows] == [['Associate Professor'], ['Professor'], ['Professor']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_ensc_any'][1].search(ENSC2024)

def test_stat2016():
    rows = F.sfu_stat_any(STAT2016)
    assert [r['name_listed'] for r in rows] == ['Altman, Rachel', 'Bingham, Derek', 'Bornn, Luke']
    assert [r['titles'] for r in rows] == [['Faculty'], ['Faculty'], ['Faculty']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_stat_any'][1].search(STAT2016)

def test_stat2020():
    rows = F.sfu_stat_any(STAT2020)
    assert [r['name_listed'] for r in rows] == ['Altman, Rachel', 'Bégin, Jean-François', 'Niemi, Jarod', 'Yang, Jingyu']
    assert [r['titles'] for r in rows] == [['Faculty'], ['Faculty'], ['E-mail address'], ['E-mail address']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_stat_any'][1].search(STAT2020)

def test_stat2024():
    rows = F.sfu_stat_any(STAT2024)
    assert [r['name_listed'] for r in rows] == ['Altman, Rachel', 'Bingham, Derek', 'Bégin, Jean-François']
    assert [r['titles'] for r in rows] == [['Associate Professor'], ['Professor'], ['Assistant Professor']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_stat_any'][1].search(STAT2024)

def test_siat2016():
    rows = F.sfu_siat_any(SIAT2016)
    assert [r['name_listed'] for r in rows] == ['Gabriela Aceves-Sepulveda', 'Alissa Antle', 'Lyn Bartram']
    assert [r['titles'] for r in rows] == [['Assistant Professor'], ['Professor'], ['Associate Professor, Graduate Chair']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_siat_any'][1].search(SIAT2016)

def test_siat2020():
    rows = F.sfu_siat_any(SIAT2020)
    assert [r['name_listed'] for r in rows] == ['Gabriela Aceves-Sepulveda', 'Alissa N. Antle', 'Lyn Bartram']
    assert [r['titles'] for r in rows] == [['Assistant Professor'], ['Professor'], ['Professor']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_siat_any'][1].search(SIAT2020)

def test_siat2024():
    rows = F.sfu_siat_any(SIAT2024)
    assert [r['name_listed'] for r in rows] == ['Gabriela Aceves-Sepulveda', 'Alissa Antle', 'Sheelagh Carpendale']
    assert [r['titles'] for r in rows] == [['Associate Professor'], ['Professor'], ['Associate member']]
    assert '@' not in str(rows).replace('person@sfu.ca', '')
    assert F.FORMATS['sfu_siat_any'][1].search(SIAT2024)

def test_stat_group_headings_become_titles_and_divisions():
    rows = F.sfu_stat_any(STAT2020)
    assert {r['division'] for r in rows} == {r['titles'][0] for r in rows} and len({r['division'] for r in rows}) == 2

def test_clf_ignores_commented_old_items():
    assert len(F.sfu_clf_directory(STAT2024)) == 3 and len(F.sfu_clf_directory(ENSC2024)) == 3

def test_not_paged():
    for k in ('CS2016', 'CS2024', 'SIAT2024', 'STAT2024', 'ENSC2024'):
        assert not F.is_paged(globals()[k])

CS2025 = '<html><body><h2>School of Computing Science</h2><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/computing/people/faculty/faculty-members/yagiz-aksoy.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/computing/people/faculty/faculty-members/yagiz-aksoy.img.-370524598.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/computing/people/faculty/faculty-members/yagiz-aksoy.html">Aksoy, Yagiz</a>\n<span class="position">Assistant Professor</span>\n\n\n<a arial-label="office" class="faculty-profile-icon office" href="https://roomfinder.sfu.ca/apps/sfuroomfinder_web/?q=TASC1%209019" target="_blank" title="office"><span>TASC1 9019</span></a>\n</div>\n</div><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/computing/people/faculty/faculty-members/alaa-alameldeen.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/computing/people/faculty/faculty-members/alaa-alameldeen.img.547765910.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/computing/people/faculty/faculty-members/alaa-alameldeen.html">Alameldeen, Alaa</a>\n<span class="position">Associate Professor</span>\n\n\n<a arial-label="office" class="faculty-profile-icon office" href="https://roomfinder.sfu.ca/apps/sfuroomfinder_web/?q=TASC1%209011" target="_blank" title="office"><span>TASC1 9011</span></a>\n</div>\n</div><h2><a id="emeriti"></a>Emeriti &amp; Retired Faculty</h2><div class="clf-fdi">\n<div class="clf-fdi__image">\n<a href="/fas/computing/people/faculty/emeriti-faculty-members/stella.html"><img onerror="this.onerror=null;this.src=\'/etc/designs/clf/clientlibs/faculty-profile/silhouette.png\';" src="/content/sfu/fas/computing/people/faculty/emeriti-faculty-members/stella.img.-1749080009.png"/></a>\n</div>\n<div class="clf-fdi__profile">\n<a class="faculty-name" href="/fas/computing/people/faculty/emeriti-faculty-members/stella.html">Atkins, Stella</a>\n<span class="position">Professor Emeritus</span>\n\n\n<a arial-label="office" class="faculty-profile-icon office" href="" target="_blank" title="office"><span></span></a>\n</div>\n</div></body></html>'


def test_cs2025_clf_with_dispatch():
    rows = F.sfu_cs_any(CS2025)
    assert [r['name_listed'] for r in rows] == ['Aksoy, Yagiz', 'Alameldeen, Alaa', 'Atkins, Stella']
    assert [r['titles'] for r in rows] == [['Assistant Professor'], ['Associate Professor'], ['Professor Emeritus']]
    assert [r['division'] for r in rows] == ['School of Computing Science'] * 2 + ['Emeriti & Retired Faculty']
    assert len(F.sfu_cs_any(CS2016)) == 3
    assert not F.is_paged(CS2025)

ENSC2016B = '<html><body><h3>Faculty</h3><div class="text"><h4><a href="/engineering/faculty-and-staff/faculty/ivan_bajic.html">Ivan Bajic</a><br/>\n</h4>\n<p><b>Associate Professor</b><br/>\nArea: Signal Processing<br/></p>\n</div><h3>Faculty</h3><div class="text"><h4><a href="/engineering/faculty-and-staff/faculty/faisal_beg.html">Faisal Beg</a><br/>\n</h4>\n<p><b>Professor</b><br/>\nArea: Biomedical Engineering<br/></p>\n</div></body></html>'

ENSC2023 = '<html><body><h3>Research Faculty</h3><div class="text"><h4><a href="/engineering/faculty-and-staff/faculty/andrew_rawicz.html">Andrew Rawicz</a><br/>\n</h4>\n<p><b>Professor<br/>\n</b>Area: Biomedical Engineering<br/></p>\n</div><h3>Teaching Faculty</h3><div class="text"><h4><a href="/engineering/faculty-and-staff/faculty/craig_scratchley.html">Craig Scratchley</a><br/>\n</h4>\n<p><b>Senior Lecturer<br/>\n</b>Area: Computer Engineering<br/></p>\n</div><h3>Practitioner Faculty</h3><div class="text"><h4><a href="/engineering/faculty-and-staff/faculty/pierre_lane.html">P</a><a href="/engineering/faculty-and-staff/faculty/pierre_lane.html">ierre Lane</a><br/>\n</h4>\n<p><b>Associate Professor of Professional Practice<br/>\n</b>Area: Biomedical Engineering<br/>\n\xa0\xa0</p>\n</div></body></html>'


def test_ensc_people_text_2016_and_split_name_2023():
    assert [r['name_listed'] for r in F.sfu_ensc_any2(ENSC2016B)] == ['Ivan Bajic', 'Faisal Beg']
    rows = F.sfu_ensc_any2(ENSC2023)
    assert [r['name_listed'] for r in rows] == ['Andrew Rawicz', 'Craig Scratchley', 'Pierre Lane']
    assert [r['titles'] for r in rows] == [['Professor'], ['Senior Lecturer'], ['Associate Professor of Professional Practice']]
    assert [r['division'] for r in rows] == ['Research Faculty', 'Teaching Faculty', 'Practitioner Faculty']
    assert not F.is_paged(ENSC2023)

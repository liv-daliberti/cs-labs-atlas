"""Columbia CS faculty-page formats: fixtures are rows cut from real stored Wayback captures of www.cs.columbia.edu/people/faculty/
(20160620 table page, 20200617 WordPress page). Contact lines (office, phone, e-mail) must never come back."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

TABLE_2016 = '<table width="100%" class="listPersons" border="0" cellpadding="3">\n<tr>\n\t\t<td id="emeritus-photo-24532"><a class="listphoto"  href="http://www.mit.edu/~andoni/"><img alt="" src="/mice/persons/getPhoto.php?personID=24532" class="listphoto" border="0"  ></a></td>\n\t\t<td valign="top" id="emeritus-bio-24532"><a href="http://www.mit.edu/~andoni/">Andoni, Alexandr&nbsp;</a><font size=\'2\'><br>Associate Professor</font><br><br><b>Office: </b>420 Mudd<br><b>Phone: </b>(212) 853-0685<br><b>Email: </b><script type="text/javascript">\nhideemail(\'\', \'andoni\',\'cs.columbia.edu\',\'\',\'\')\n</script><br><br><b>Research Interests:</b> Algorithmic Foundations of Massive Data, including Sublinear Algorithms, High-dimensional Geometry, Theoretical Machine Learning<br><div class="bio-links"><a href=\'http://www.mit.edu/~andoni/andoni.pdf\' target=\'_blank\'>CV&nbsp;<img src=\'/icons/pdf_file.png\' style=\'width:18px;padding-bottom:10px;\' align=\'middle\'></a></div></td>\n\t</tr>\n</table>\n<h2><span class="emeritus">Faculty Emeritus and Former Faculty</span></h2>\n<table width="100%" class="listPersons" border="0" cellpadding="3">\n<tr>\n\t\t<td id="emeritus-photo-7646"><a class="listphoto"  href="http://www.ee.columbia.edu/~egc"><img alt="" src="/mice/persons/getPhoto.php?personID=7646" class="listphoto" border="0"  ></a></td>\n\t\t<td valign="top" id="emeritus-bio-7646"><a href="http://www.ee.columbia.edu/~egc">Coffman, Ed&nbsp;</a><font size=\'2\'><br>Professor Emeritus</font><br><br><b>Email: </b><script type="text/javascript">\nhideemail(\'\', \'coffman\',\'cs.columbia.edu\',\'\',\'\')\n</script><br><br></td>\n\t</tr>\n</table>\n'

WP_2020 = '<div class="entry-content"><a id="faculty"></a><div class="faculty-area">\n<div class="row faculty-row">\n    <div class="col-xs-12 col-sm-4">\n        <div class="faculty-pic">\n            <a target="_blank" href="http://www.cs.columbia.edu/~allen">\n                <img src="https://www.cs.columbia.edu/mice/persons/getPhoto.php?personID=93" alt="Peter Kirby Allen" biography>\n            </a>\n        </div>\n    </div>\n    <div class="col-xs-12 col-sm-8">\n           <div class="faculty-details">\n               <div class="faculty-name-and-title">\n                   <span class="faculty-name">\n                       <a href="http://www.cs.columbia.edu/~allen">Allen, Peter Kirby</a>\n                   </span>\n                   <div class="faculty-title">\n\t\t\t\t\t\t<small>\t\t\t\t\t\t\t\t  Professor\n\t\t\t\t\t\t\t\t</small>\n                   </div>\n               </div>\n                                  <div class="faculty-contact-info">\n                   <ul>\n\t\t\t\t\t   <li><strong>Office: </strong> 619 CEPSR                       <li><strong>Phone: </strong> 212-939-7093\n                       <li><strong>Email: </strong> <a href="mailto:allen@cs.columbia.edu">allen@cs.columbia.edu</a>\n                   </ul>\n               </div>\n                                                 <div class="faculty-interests">\n                   Interests: Robotics, Vision, 3-D modeling\n               </div>\n                              \n                              <div class="faculty-links">\n                                                         <a href="http://www.cs.columbia.edu/~allen"><img src="https://www.cs.columbia.edu/wp-content/themes/columbia-cs/assets/img/www.png"></a>                   \n               </div>\n           </div>\n    </div>\n</div>\n<hr>\n</div>\n<a id="emeritus"></a><h2>Faculty Emeritus and Former Professors</h2><div class="faculty-area">\n<div class="row faculty-row">\n    <div class="col-xs-12 col-sm-4">\n        <div class="faculty-pic">\n            <a target="_blank" href="https://www.cs.columbia.edu/~coffman">\n                <img src="https://www.cs.columbia.edu/mice/persons/getPhoto.php?personID=7646" alt="Ed Coffman" biography>\n            </a>\n        </div>\n    </div>\n    <div class="col-xs-12 col-sm-8">\n           <div class="faculty-details">\n               <div class="faculty-name-and-title">\n                   <span class="faculty-name">\n                       <a href="https://www.cs.columbia.edu/~coffman">Coffman, Ed </a>\n                   </span>\n                   <div class="faculty-title">\n\t\t\t\t\t\t<small>\t\t\t\t\t\t\t\t\t  Professor Emeritus\n\t\t\t\t\t\t\t\t</small>\n                   </div>\n               </div>\n                                                 <div class="faculty-interests">\n                   Interests: Probabilistic Analysis of Algorithms and Networks; Stochastic Analysis: Internet Congestion, Sensor Systems, Cognitive Radio, Molecular Computing\n               </div>\n                              \n                              <div class="faculty-links">\n                                                         <a href="https://www.cs.columbia.edu/~coffman"><img src="https://www.cs.columbia.edu/wp-content/themes/columbia-cs/assets/img/www.png"></a>                   \n               </div>\n           </div>\n    </div>\n</div>\n<hr>\n</div></div>\n'


def test_table_2016_names_titles_and_sections():
    rows = F.columbia_cs_table(TABLE_2016)
    assert len(rows) == 2
    assert rows[0]['division'] == 'Faculty' and rows[1]['division'] == 'Faculty Emeritus and Former Faculty'
    assert all(r['name_listed'] and r['titles'] for r in rows)
    assert '@' not in str(rows) and 'Phone' not in str(rows) and 'CEPSR' not in str(rows)
    assert F.parse(TABLE_2016)[0] == 'columbia_cs_table'


def test_wp_rows_2020_sections_and_no_contact_lines():
    rows = F.columbia_cs_wp_rows(WP_2020)
    assert [(r['name_listed'], r['division']) for r in rows][0] == ('Allen, Peter Kirby', 'Faculty')
    assert rows[0]['titles'] == ['Professor']
    assert rows[1]['division'] == 'Faculty Emeritus and Former Professors'
    assert '212-939' not in str(rows) and 'mailto' not in str(rows) and 'CEPSR' not in str(rows)
    assert F.parse(WP_2020)[0] == 'columbia_cs_wp_rows'
    assert not F.is_paged(WP_2020)


def test_any_dispatches_both_eras():
    assert [r['name_listed'] for r in F.columbia_cs_any(TABLE_2016)] == [r['name_listed'] for r in F.columbia_cs_table(TABLE_2016)]
    assert [r['name_listed'] for r in F.columbia_cs_any(WP_2020)] == [r['name_listed'] for r in F.columbia_cs_wp_rows(WP_2020)]

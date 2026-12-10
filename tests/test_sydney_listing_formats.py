"""University of Sydney School of IT / Computer Science listing formats. Fixtures are cut from real stored Wayback captures:
2016 table pages (sydney.edu.au/engineering/it/about/people/lecturers.shtml, 20160605), the 2017 A-Z StaffList (.../people/list.php, 20170520) and the
2020 'School staff' accordion page (www.sydney.edu.au/engineering/schools/school-of-computer-science/school-staff.html, 20201001). Office, phone and
e-mail lines (obfuscated or not) must never come back."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

T2016 = '<table class="tabledata_blue">\n      <thead>\n        <tr valign="top">\n          <th>&#xA0;Lecturers</th>\n          <th>&#xA0;</th>\n        </tr>\n      </thead>\n      <tbody><tr class="white" valign="top">\n          <td>\n            <p><strong><strong><strong><a name="wei-bao"></a>Wei Bao, Dr<br>Lecturer in Networks and Systems<br></strong></strong></strong></p>\n            <p>&#65279;4W-425</p>\n            \n          </td>\n          <td>&#xA0;</td>\n        </tr><tr valign="top">\n          <td><strong><strong><a name="vchung"></a><a href="http://www.it.usyd.edu.au/about/people/staff/chung.shtml">Vera Chung</a>, Dr<br>Lecturer</strong></strong><p>3E-345</p>\n            \n            \n            <p>Image Processing; Watermarking; FPGA; Data Mining.</p>\n          </td>\n          <td>&#xA0;<img alt="Vera Chung" height=120 src="http://www.it.usyd.edu.au/about/people/staff/chung.jpg" width=120></td>\n        </tr><tr class="white" valign="top">\n          <td>\n            <p><strong><strong><strong><a name="gramoli"></a>Vincent Gramoli, Dr<br>Senior Lecturer in Distributed Systems</strong></strong></strong></p>\n            <p>&#65279;4W-417</p>\n            \n                        <p>Concurrent Programming and Distributed Systems</p>\n          </td>\n          <td>&#xA0;<img alt="Vincent Gramoli" height=256 src="http://api.profiles.sydney.edu.au/AcademicProfiles/profile/resource?urlid=vincent.gramoli" width=180></td>\n        </tr></tbody></table>'

LIST2017 = '<ul class="academic-staff-list results">\n                                                                                                                <li>\n                    <h2>B</h2>\n                    <ul class="column three">\n                                                        <li>\n                                                <a href="http://sydney.edu.au/engineering/people/wei.bao.php">\n                            Wei BAO                        </a>\n                                            </li>\n                                                                                                                                        <li>\n                                                <a href="http://sydney.edu.au/engineering/people/athman.bouguettaya.php">\n                            Athman BOUGUETTAYA                        </a>\n                                            </li>\n                                                                                                                                                    \t\t</ul>\n            \t</li>\n            \t                    <li>\n                    <h2>C</h2>\n                    <ul class="column three">\n                                                        <li>\n                                                <a href="http://sydney.edu.au/engineering/people/tom.cai.php">\n                            Weidong CAI                        </a>\n                                            </li>\n                                                                                                                                        <li>\n                                                <a href="http://sydney.edu.au/engineering/people/vera.chung.php">\n                            Vera CHUNG                        </a>\n                                            </li>\n                                                                                                                                        <li>\n                                                <a href="http://sydney.edu.au/engineering/people/james.r.curran.php">\n                            James CURRAN                        </a>\n                                            </li>\n                                                                                                                                                    \t\t</ul>\n            \t</li>\n            \t                    <li>\n                    </ul></li></ul>'

ACC2020 = '<h3 class="b-title--first">\n     \n         Academics\n     \n</h3>\n\n    \n    <div class="b-js-anchor-in-accordion b-accordion__group panel-group b-component\n                " data-open-single="false" id="uniqueId_hXhsutqm" aria-multiselectable="true">\n\n        \n        \n            \n            \n    <div class="b-accordion__item panel b-js-accordion-item">\n        <div id="uniqueId_hXhsutqm_0_heading">\n            <h4 class="b-accordion__title">\n                <a title="Algorithms and visualisation" href="javascript:void(0)" class="b-accordion__link b-accordion__link--size-corporate b-js-accordion-button\n                        js-analytics-accordian-wide-button js-analytics-accordian-wide\n                        collapsed" role="button" data-toggle="collapse" data-target="#uniqueId_hXhsutqm_0_panel" aria-expanded="false" aria-controls="uniqueId_hXhsutqm_0_panel">\n                    Algorithms and visualisation\n                </a>\n            </h4>\n        </div>\n\n        <div id="uniqueId_hXhsutqm_0_panel" class="collapse " aria-labelledby="uniqueId_hXhsutqm_0_heading">\n            <div class="b-accordion__content b-accordion__content--corporate">\n                <div class="content richTextModule"><p>Professor Emeritus <a href="https://sydney.edu.au/engineering/people/peter.eades.php">Peter Eades</a></p>\n<p>Professor\xa0<a href="https://sydney.edu.au/engineering/people/joachim.gudmundsson.php">Joachim Gudmundsson</a></p>\n<p>Professor <a href="https://sydney.edu.au/engineering/people/seokhee.hong.php">Seok-Hee Hong</a></p>\n<p>Associate Professor <a href="https://sydney.edu.au/engineering/people/masa.takatsuka.php">Masahiro Takatsuka</a></p>\n<p>Dr <a href="https://sydney.edu.au/engineering/people/lijun.chang.php">Lijun Chang</a></p>\n<p>Dr <a href="https://sydney.edu.au/engineering/people/julian.mestre.php">Julian Mestre</a></p>\n<p>Dr <a href="https://sydney.edu.au/engineering/people/andre.vanrenssen.php">Andre van Renssen</a></p>\n<p>Dr John Stavrakakis</p>\n<p>Dr <a href="https://sydney.edu.au/engineering/about/our-people/academic-staff/william-umboh.html">William Umboh</a></p>\n</div>\n            </div>\n        </div>\n    </div>\n\n        \n            \n            \n    </div></div>'
JS_SHELL_2024 = '<div class="superzone" id="skip-to-content"> <div><div class="b-js-predictive-staff-listing"></div> <div class="b-js-staff-listing"></div></div> </div>'


def test_2016_tables_with_and_without_links_and_section():
    rows = F.sydney_it_tables(T2016)
    assert [r['name_listed'] for r in rows] == ['Wei Bao', 'Vera Chung', 'Vincent Gramoli']
    assert rows[0]['titles'] == ['Dr', 'Lecturer in Networks and Systems'] and rows[0]['profile'] is None
    assert rows[1]['profile'].endswith('chung.shtml') and rows[1]['division'] == 'Lecturers'
    assert '4W-' not in str(rows) and 'dot' not in str(rows) and 'Image Processing' not in str(rows)
    assert F.parse(T2016)[0] == 'sydney_it_tables' or F.sydney_cs_any(T2016) == rows
    assert not F.is_paged(T2016)


def test_2017_staff_list_names_only():
    rows = F.sydney_it_staff_list(LIST2017)
    assert [r['name_listed'] for r in rows] == ['Wei BAO', 'Athman BOUGUETTAYA', 'Weidong CAI', 'Vera CHUNG', 'James CURRAN']
    assert all(r['titles'] == [] and r['profile'].startswith('http://sydney.edu.au/engineering/people/') for r in rows)
    assert F.sydney_cs_any(LIST2017) == rows and not F.is_paged(LIST2017)


def test_2020_accordion_groups_titles_and_unlinked_person():
    rows = F.sydney_cs_school_staff(ACC2020)
    names = [r['name_listed'] for r in rows]
    assert names[0] == 'Peter Eades' and 'John Stavrakakis' in names and len(rows) == 9
    eades = rows[0]
    assert eades['titles'] == ['Professor Emeritus'] and eades['division'] == 'Algorithms and visualisation'
    assert dict((r['name_listed'], r['titles']) for r in rows)['John Stavrakakis'] == ['Dr']
    assert F.sydney_cs_any(ACC2020) == rows and not F.is_paged(ACC2020)


def test_js_shell_2024_parses_to_nothing():
    assert F.sydney_cs_any(JS_SHELL_2024) == []


ACC2018 = (
    '<h3 class="b-title--first">\n Academics\n</h3><div class="b-accordion__item panel"><h4 class="b-accordion__title">'
    '<a title="In order of seniority" href="javascript:void(0)" class="b-accordion__link">\n In order of seniority\n </a></h4>'
    '<div class="content richTextModule"><p>Professor <a href="http://sydney.edu.au/engineering/people/joseph.davis.php">Joseph Davis</a>, Information systems and services</p>\n'
    '<p><a href="http://sydney.edu.au/engineering/people/joseph.davis.php"></a>Professor <a href="http://sydney.edu.au/engineering/people/alan.fekete.php">Alan Fekete</a>, Enterprise software systems</p>\n'
    '<p>Associate Professor <a href="http://sydney.edu.au/engineering/people/tom.cai.php">Weidong Cai</a>, Visual media processing and retrieval</p>\n</div></div>'
    '<h3 class="b-title--first">\n Professional staff\n</h3><div class="b-accordion__item panel"><h4><a class="b-accordion__link">Administration</a></h4>'
    '<div class="content richTextModule"><p>Ms <a href="x">Someone Else</a>, Enquiries Officer</p></div></div>'
)


def test_2018_accordion_stray_empty_link_and_professional_staff_skipped():
    rows = F.sydney_cs_school_staff(ACC2018)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Joseph Davis', ['Professor']), ('Alan Fekete', ['Professor']), ('Weidong Cai', ['Associate Professor'])]
    assert rows[0]['division'] == 'In order of seniority'


def _stub(href, printed, position):
    return ('<div class="profileStub-module-scss-module__x__profileStub" data-qa="%s?nsh"><div><a data-qa="profileStubLink" href="%s?nsh">%s</a>'
            '<ul aria-label="Positions" class="u"><li class="media userStub-module-scss-module__x__position">%s</li>'
            '<li class="media userStub-module-scss-module__x__department">Faculty of Engineering</li>'
            '<li class="iconAndContentRow userStub__positionItem"><svg><path d="M1"></path></svg>%s Faculty of Engineering</li></ul></div></div>') % (href, href, printed, position, position)


PROFILES2026 = ('<ul class="pageContents"><li>' + _stub('/wei.bao', 'Associate Professor Wei Bao', 'Associate Professor in Networks and Security') + '</li><li>'
                + _stub('/clement.canonne', 'Dr Clement Canonne', 'Senior Lecturer') + '</li><li>' + _stub('/tony.wirth', 'Professor Tony Wirth', 'Head of School, Computer Science')
                + '</li></ul>')   # structure of profiles.sydney.edu.au/groups/177744/experts?perPage=100 as fetched 2026-12-10 (72 stubs there)


def test_2026_profiles_group_splits_honorific_and_keeps_position():
    rows = F.sydney_profiles_group(PROFILES2026)
    assert [r['name_listed'] for r in rows] == ['Wei Bao', 'Clement Canonne', 'Tony Wirth']
    assert rows[0]['titles'] == ['Associate Professor', 'Associate Professor in Networks and Security'] and rows[0]['quote_name'] == 'Associate Professor Wei Bao'
    assert rows[1]['titles'] == ['Dr', 'Senior Lecturer'] and rows[2]['titles'][1] == 'Head of School, Computer Science'
    assert F.sydney_cs_any(PROFILES2026) == rows and not F.is_paged(PROFILES2026)


ACC2022 = ('<h3 class="b-title--first"> Academic Staff </h3><div class="b-accordion__item panel"><h4><a title="Algorithms and visualisation" class="b-accordion__link"> Algorithms and visualisation </a></h4>'
           '<div class="content richTextModule"><p> Professor Emeritus <a></a><a href="https://www.sydney.edu.au/engineering/about/our-people/academic-staff/peter-eades.html">Peter Eades</a></p>'
           '<p> <span style="">Professor </span><a style="background-color: rgb(240,240,240);"></a><a href="https://www.sydney.edu.au/engineering/about/our-people/academic-staff/seokhee-hong.html">Seok-Hee Hong</a></p>'
           '<p>Dr <a href="https://www.sydney.edu.au/engineering/about/our-people/academic-staff/lijun-chang.html">Lijun Chang<br /> </a></p></div></div>')   # 20220521 capture: heading is "Academic Staff"


def test_2022_accordion_heading_academic_staff_and_empty_anchors():
    rows = F.sydney_cs_school_staff(ACC2022)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Peter Eades', ['Professor Emeritus']), ('Seok-Hee Hong', ['Professor']), ('Lijun Chang', ['Dr'])]

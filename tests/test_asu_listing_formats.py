"""ASU SCAI/CIDSE/ECEE listing formats (WEBDIR_API_2026: three records of the live search.asu.edu web-directory API answer, fields trimmed to name, title, class and eid). Fixtures are entries cut from real stored Wayback captures (contact lines, images and research-interest text removed):
cidse.engineering.asu.edu/facultyandresearch/directory/faculty/ (20160614), .../directory/emeritus/ (20170517), ecee.engineering.asu.edu/directory/ (20160602) and /directory-page/ (20200619), cidse.engineering.asu.edu/faculty/ (20200815),
scai.engineering.asu.edu/faculty/ (20220519), scai.engineering.asu.edu/faculty/emeritus/ (20220701), faculty.engineering.asu.edu/directory/scai/rank/ (20250526)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

PORTFOLIO_2016 = '<section class="portfolios sortable"><header class="sort_by_cat"><span>Show:</span><a class="current" data-value="all" href="#">All</a><a data-value="full-professor" href="#">Professor</a><a data-value="associate-professor" href="#">Associate Professor</a><a data-value="assistant-professor" href="#">Assistant Professor</a><a data-value="professor-of-practice" href="#">Professor of Practice</a><a data-value="lecturer" href="#">Lecturer</a></header><div class="portfolio_wrap"><ul class="portfolio_four_columns portfolio_container"><li class="portfolio_item portfolio_with_image hentry" data-id="9179" data-type="doc" data-cat="lecturer,software-engineering"><div class="portfolio_details"><div class="portfolio_title entry-title"><a href="http://cidse.engineering.asu.edu/directory/acuna-ruben/" target="_self" title="Acuna, Ruben">Acuna, Ruben</a></div><div class="portfolio_desc entry-content">Scientific workflows, data management, proteomics</div></div></li><li class="portfolio_item portfolio_with_image hentry" data-id="1470" data-type="doc" data-cat="computer-engineering-faculty,computer-science-and-engineering,data-management,network-science-and-systems,full-professor"><div class="portfolio_details"><div class="portfolio_title entry-title"><a href="http://cidse.engineering.asu.edu/directory/ahn-gail-joon/" target="_self" title="Ahn, Gail-Joon">Ahn, Gail-Joon</a></div><div class="portfolio_desc entry-content">Vulnerability and risk management, authentication and access control, security architecture for distributed systems, identity management, policy analysis and enforcement, formal models for computer security, and cyber crime analysis</div></div></li><li class="portfolio_item portfolio_with_image hentry" data-id="7550" data-type="doc" data-cat="assistant-professor,software-and-systems-engineering,software-engineering"><div class="portfolio_details"><div class="portfolio_title entry-title"><a href="http://cidse.engineering.asu.edu/directory/amresh-ashish/" target="_self" title="Amresh, Ashish">Amresh, Ashish</a></div><div class="portfolio_desc entry-content">Serious games research, computer graphics, human-computer interaction, computer science education, K-12 STEM education</div></div></li></ul></div></section>'

DIVI_2020 = '<article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/10123">Douglas Montgomery</a><br /></strong>Regents Professor<br />Industrial Engineering</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/20861">Kasim Candan</a><br /></strong>Professor<br />Computer Science and Engineering</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/356293">Jing Li</a><br /></strong>Associate Professor,\xa0Industrial Engineering<br />Graduate Program Chair, Industrial Engineering</p></div></article>'

DIVI_2022 = '<article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><a href="https://isearch.asu.edu/profile/3410924/"><strong>Dimitri Bertsekas</strong></a><br />Fulton Chair of Computational Decision Making</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/231973">Chitta Baral</a><br /></strong>Professor<br />Graduate Program Chair, Computer Science and Engineering</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/1736009">Ajay Bansal</a><br /></strong>Assistant Professor</p></div></article>'

DIVI_EMERITUS_2022 = '<article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><a href="https://isearch.asu.edu/profile/3572"><strong>James Bailey</strong></a><br />Professor Emeritus</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><a href="https://isearch.asu.edu/profile/42976"><strong>Robert Barnhill</strong></a><br />Professor Emeritus</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/75201">Partha Dasgupta</a><br /></strong>Associate Professor Emeritus</p></div></article>'

PORTFOLIO_EMERITUS_2017 = '<div id="content"><h1 class="entry-title">Emeritus</h1><ul class="portfolio_container"><li class="portfolio_item portfolio_with_image hentry" data-id="2133" data-type="doc" data-cat="emeritus,industrial-engineering,software-and-systems-engineering"><div class="image_styled portfolio_image"><div class="image_frame effect-icon" style="height:152px"><div class="image_shadow_wrap"><a class="image_icon_doc"  title="Anderson-Rowland, Mary" href="https://cidse.engineering.asu.edu/directory/anderson-rowland-mary/"></a></div></div></div><div class="portfolio_details"><div class="portfolio_title entry-title">Anderson-Rowland, Mary</div></div></li><li class="portfolio_item portfolio_with_image hentry" data-id="2231" data-type="doc" data-cat="emeritus"><div class="image_styled portfolio_image"><div class="image_frame effect-icon" style="height:152px"><div class="image_shadow_wrap"><a class="image_icon_doc"  title="Bailey, James" href="https://cidse.engineering.asu.edu/directory/bailey-james/"></a></div></div></div><div class="portfolio_details"><div class="portfolio_title entry-title">Bailey, James</div></div></li><li class="portfolio_item portfolio_with_image hentry" data-id="2214" data-type="doc" data-cat="emeritus"><div class="image_styled portfolio_image"><div class="image_frame effect-icon" style="height:152px"><div class="image_shadow_wrap"><a class="image_icon_doc"  title="Barnhill, Robert" href="https://cidse.engineering.asu.edu/directory/barnhill-robert/"></a></div></div></div><div class="portfolio_details"><div class="portfolio_title entry-title">Barnhill, Robert</div></div></li></ul></div>'

ECEE_PORTFOLIO_2016 = '<div class="et_pb_portfolio_items"><div id="post-5096" class="et_pb_portfolio_item project_category_tenure-and-tenure-track-faculty post-5096 project type-project status-publish has-post-thumbnail hentry project_category-tenure-and-tenure-track-faculty">\n\t\t\t\t\t\t\t\t<a href="http://ecee.engineering.asu.edu/people/james-aberle/">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\n\t\t\t\t\t\t\t<h2><a href="http://ecee.engineering.asu.edu/people/james-aberle/">James Aberle</a></h2>\n\t\t\t\n\t\t\t            \t<p class="excerpt">Associate Professor<br>\nAntennas and RF systems for wireless communications, modeling of complex electromagnetic phenomena</p>\n                <a href="http://ecee.engineering.asu.edu/people/james-aberle/" class="read_more">View profile</a>\n            </div><!-- .et_pb_portfolio_item --><div id="post-5094" class="et_pb_portfolio_item project_category_lecturers post-5094 project type-project status-publish has-post-thumbnail hentry project_category-lecturers">\n\t\t\t\t\t\t\t\t<a href="http://ecee.engineering.asu.edu/people/glen-abousleman/">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\n\t\t\t\t\t\t\t<h2><a href="http://ecee.engineering.asu.edu/people/glen-abousleman/">Glen Abousleman</a></h2>\n\t\t\t\n\t\t\t            \t<p class="excerpt">Faculty Associate<br>\n<br />\n<br />\n</p>\n                <a href="http://ecee.engineering.asu.edu/people/glen-abousleman/" class="read_more">View profile</a>\n            </div><!-- .et_pb_portfolio_item --><div id="post-5088" class="et_pb_portfolio_item project_category_staff post-5088 project type-project status-publish has-post-thumbnail hentry project_category-staff">\n\t\t\t\t\t\t\t\t<a href="http://ecee.engineering.asu.edu/people/delilah-alirez/">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\n\t\t\t\t\t\t\t<h2><a href="http://ecee.engineering.asu.edu/people/delilah-alirez/">Delilah Alirez</a></h2>\n\t\t\t\n\t\t\t            \t<p class="excerpt">Business Operations Specialist<br />\n<br />\n<br />\n</p>\n                <a href="http://ecee.engineering.asu.edu/people/delilah-alirez/" class="read_more">View profile</a>\n            </div><!-- .et_pb_portfolio_item --><div id="post-5025" class="et_pb_portfolio_item project_category_adjunct-faculty post-5025 project type-project status-publish has-post-thumbnail hentry project_category-adjunct-faculty">\n\t\t\t\t\t\t\t\t<a href="http://ecee.engineering.asu.edu/people/alan-chin/">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\n\t\t\t\t\t\t\t<h2><a href="http://ecee.engineering.asu.edu/people/alan-chin/">Alan Chin</a></h2>\n\t\t\t\n\t\t\t            \t<p class="excerpt">Adjunct Faculty</br>\n</p>\n                <a href="http://ecee.engineering.asu.edu/people/alan-chin/" class="read_more">View profile</a>\n            </div><!-- .et_pb_portfolio_item --></div>'

ECEE_DIVI_2020 = '<article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/274666">Glen Abousleman</a><br />\n</strong>Faculty Associate</p></div></article><article id="post-1" class="et_pb_post clearfix"><div class="et_pb_text_inner"><p><strong><a href="https://isearch.asu.edu/profile/1078869">Delilah Alirez</a><br /></strong>Business Operations Specialist Senior</p></div></article>'

WEBDIR_API_2026 = '{"meta": {"engine": {"name": "meta-web-dir-faculty-staff", "type": "meta"}, "page": {"current": 1, "total_pages": 1, "total_results": 123, "size": 200}}, "results": [{"display_name": {"raw": "Huan Liu"}, "primary_title": {"raw": ["Regents Professor"]}, "primary_simplified_empl_class": {"raw": ["Faculty"]}, "eid": {"raw": "255975"}}, {"display_name": {"raw": "Andrea Richa"}, "primary_title": {"raw": ["President\'s Professor"]}, "primary_simplified_empl_class": {"raw": ["Faculty"]}, "eid": {"raw": "198256"}}, {"display_name": {"raw": "Hokeun Kim"}, "primary_title": {"raw": ["Assistant Professor"]}, "primary_simplified_empl_class": {"raw": ["Faculty"]}, "eid": {"raw": "4842939"}}]}'

WEBDIR_2025 = '<main><div id="pf-directory" class="pfpeople-web-directory" style="" data-searchType="faculty_rank" data-pagination="20" data-depts="1661" data-alphaFilter="false" data-grid="false"></div></main>'


def test_portfolio_2016_titles_from_header_labels():
    rows = F.asu_cidse_portfolio(PORTFOLIO_2016)
    assert F.parse(PORTFOLIO_2016)[0] == 'asu_cidse_portfolio'
    assert not F.is_paged(PORTFOLIO_2016)
    assert [r['name_listed'] for r in rows] == ['Acuna, Ruben', 'Ahn, Gail-Joon', 'Amresh, Ashish']
    assert rows[0]['titles'] == ['Lecturer'] and rows[1]['titles'] == ['Professor']
    assert all(r['quote_parts'][0] == r['name_listed'] for r in rows)
    assert '@' not in str(rows)


def test_divi_2020_cidse_faculty_cards():
    rows = F.asu_scai_any(DIVI_2020)
    assert F.parse(DIVI_2020)[0] == 'asu_scai_divi_posts'
    assert [r['name_listed'] for r in rows] == ['Douglas Montgomery', 'Kasim Candan', 'Jing Li']
    assert rows[0]['titles'][0] == 'Regents Professor' and rows[1]['titles'][0] == 'Professor'
    assert rows[2]['titles'][0].startswith('Associate Professor')
    assert all(r['profile'].startswith('https://isearch.asu.edu/profile/') for r in rows)
    assert not F.is_paged(DIVI_2020) and '@' not in str(rows)


def test_divi_2022_scai_faculty_cards():
    rows = F.asu_scai_any(DIVI_2022)
    assert [r['name_listed'] for r in rows] == ['Dimitri Bertsekas', 'Chitta Baral', 'Ajay Bansal']
    assert rows[1]['titles'] == ['Professor', 'Graduate Program Chair, Computer Science and Engineering']
    assert rows[2]['titles'] == ['Assistant Professor']


def test_divi_emeritus_2022():
    rows = F.asu_scai_any(DIVI_EMERITUS_2022)
    assert [r['name_listed'] for r in rows] == ['James Bailey', 'Robert Barnhill', 'Partha Dasgupta']
    assert rows[2]['titles'] == ['Associate Professor Emeritus']


def test_webdir_shell_2025_has_no_people():
    assert F.asu_scai_any(WEBDIR_2025) == [] and F.asu_webdir_shell(WEBDIR_2025) == []
    assert not F.is_paged(WEBDIR_2025)


def test_portfolio_emeritus_2017_title_is_the_page_heading():
    rows = F.asu_scai_any(PORTFOLIO_EMERITUS_2017)
    assert len(rows) == 3 and all(r['titles'] == ['Emeritus'] and r['division'] == 'Emeritus' for r in rows)
    assert rows[0]['name_listed'] == 'Anderson-Rowland, Mary'


def test_ecee_portfolio_2016_keeps_faculty_groups_and_drops_staff():
    rows = F.asu_scai_any(ECEE_PORTFOLIO_2016)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('James Aberle', ['Associate Professor'], 'Faculty'), ('Glen Abousleman', ['Faculty Associate'], 'Lecturers'), ('Alan Chin', ['Adjunct Faculty'], 'Adjunct faculty')]
    assert '@' not in str(rows)


def test_ecee_divi_2020_directory_page_lists_every_group_with_titles():
    rows = F.asu_scai_any(ECEE_DIVI_2020)
    assert [r['name_listed'] for r in rows] == ['Glen Abousleman', 'Delilah Alirez']
    assert rows[0]['titles'] == ['Faculty Associate'] and rows[1]['titles'][0].startswith('Business Operations Specialist')


def test_webdir_api_2026_records_and_quote_blocks():
    rows = F.asu_webdir_api(WEBDIR_API_2026)
    assert F.parse(WEBDIR_API_2026)[0] == 'asu_webdir_api'
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('Huan Liu', ['Regents Professor'], 'Faculty'), ('Andrea Richa', ["President's Professor"], 'Faculty'), ('Hokeun Kim', ['Assistant Professor'], 'Faculty')]
    assert rows[0]['profile'] == 'https://search.asu.edu/profile/255975'
    jp_spec = importlib.util.spec_from_file_location('json_people', Path(__file__).resolve().parents[1].joinpath('listings', 'scripts', 'json_people.py'))
    jp = importlib.util.module_from_spec(jp_spec)
    jp_spec.loader.exec_module(jp)
    flat = ' '.join(t for _, t in jp.blocks(WEBDIR_API_2026.encode()))
    assert all(' '.join(part for part in r['quote_parts'] if part) in flat for r in rows)
    assert '@' not in str(rows)


def test_webdir_api_emeritus_has_only_home_rank_description():
    import json
    d = json.loads(WEBDIR_API_2026)
    rec = dict(d['results'][2], primary_title={'raw': [None]}, home_rank_description={'raw': ['Associate Professor Emeritus']})
    doc = json.dumps(dict(d, results=[rec]))
    assert [(r['name_listed'], r['titles']) for r in F.asu_webdir_api(doc)] == [('Hokeun Kim', ['Associate Professor Emeritus'])]

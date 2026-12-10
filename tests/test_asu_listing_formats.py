"""ASU SCAI/CIDSE listing formats. Fixtures are entries cut from real stored Wayback captures (contact lines, images and research-interest text removed):
cidse.engineering.asu.edu/facultyandresearch/directory/faculty/ (20160614), cidse.engineering.asu.edu/faculty/ (20200815),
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

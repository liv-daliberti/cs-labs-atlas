import pytest

import listing_formats as F
import listing_rows as R


def test_jhu_bme_complete_table_normalizes_source_whitespace_in_own_cells():
    page = '''<div id="main-content"><h1>JHU BME complete faculty listing</h1>
      <h2>All Department Faculty</h2><table class="stripe"><tr>
      <td class="people"><a href="/ada">Ada&nbsp;   Example, MD, PhD</a></td>
      <td class="people">Assistant&nbsp;  Professor</td></tr></table></div>'''
    rows = F.jhu_bme_complete_faculty(page)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('Ada Example', ['Assistant Professor'], 'All Department Faculty')]
    assert R.quote_of('JHU BME complete faculty listing All Department Faculty Ada Example, MD, PhD Assistant Professor', rows[0], page)


@pytest.mark.parametrize('format,page', [
    ('pku_wict_team_nav', '<li class="leftchild"><a href="/one">汤&nbsp; 帜_研究员</a></li>'),
    ('pku_wict_cards', '<ul class="m-list"><li><div class="m-tt"><a href="/one">汤&nbsp; 帜</a><em>研究员</em></div></li></ul>')])
def test_pku_padded_han_name_keeps_own_literal_name_role_binding(format, page):
    _, rows = F.parse(page, format)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('汤帜', ['研究员'])]
    assert rows[0]['quote_name'] == '汤 帜'
    assert rows[0]['quote_parts'] == ['汤 帜', '研究员']
    assert R.quote_of('汤 帜_研究员' if format.endswith('nav') else '汤 帜 研究员', rows[0], page)

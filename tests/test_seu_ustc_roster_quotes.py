import zlib

import listing_formats as F
import listing_rows as R


def flat(html):
    return R.archived_source_text(zlib.compress(html.encode()), 'text/html')[1]


def test_rank_heading_applies_to_the_last_card_without_borrowing_another_rank():
    html = '<li class="col_title"><h2>副教授</h2></li><div class="col_news_list listcon">'
    html += ''.join(f'<li class="news"><div class="news_title"><a href="/p/{n}">姓名{n}</a></div><p>' + '研究方向 ' * 40 + '</p></li>' for n in range(20))
    html += '</div>'
    rows = F.ustc_cs_cards(html)
    assert len(rows) == 20
    quote = R.quote_of(flat(html), rows[-1])
    assert quote == '姓名19 [...] 副教授'
    assert R.quote_of(flat(html).replace('副教授', 'Staff'), rows[-1]) is None


def test_seu_quotes_the_printed_teacher_category_and_its_academic_department():
    html = '<h1>教师按系别</h1><h2>计算机科学系</h2><table class="table-name"><tr>'
    html += ''.join(f'<td><a href="/p/{n}">姓名{n}</a></td>' for n in range(80))
    html += '</tr></table><h2>学院机关</h2><table class="table-name"><tr><td>办公室人员</td></tr></table>'
    rows = F.seu_department_faculty(html)
    assert len(rows) == 80
    quote = R.quote_of(flat(html), rows[-1])
    assert quote == '姓名79 [...] 教师按系别 [...] 计算机科学系'
    assert rows[-1]['titles'] == ['教师']
    assert R.quote_of(flat(html).replace('教师按系别', '目录'), rows[-1]) is None


def test_legacy_sidebar_heading_is_retained_for_the_last_named_professor():
    html = '<a class="gk">教授</a><table><tr><td>'
    html += ''.join(f'<a href="/p/{n}.html">姓名{n}</a> ' for n in range(80))
    html += '</td></tr></table>'
    rows = F.ustc_cs_legacy_sidebar(html)
    assert len(rows) == 80
    assert R.quote_of(flat(html), rows[-1]) == '姓名79 [...] 教授'

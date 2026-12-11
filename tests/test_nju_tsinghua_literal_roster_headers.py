import listing_formats as F
import listing_rows as R


def literal_quotes(html, entries):
    flat = ' '.join(' '.join(t for _, t in R.html_extract.blocks(html.encode(), 'text/html', 'https://example.edu/')).split())
    return [R.quote_of(flat, e, raw=html) for e in entries]


def test_nju_rank_and_preceding_own_heading_are_literal():
    html = """<div class="article-content"><p><strong>应用软件工程专业博士生导师</strong></p>
    <table><tr><td><a href="/luobin/">骆　斌</a>（教授）</td></tr></table>
    <p><strong>其他校内任课教师</strong></p><table><tr><td>王金庆<br>（高工）</td><td>丁二玉</td></tr></table></div>
    <footer>教授</footer>"""
    entries = F.nju_software_joomla_faculty(html)
    assert [e['name_listed'] for e in entries] == ['骆斌', '王金庆', '丁二玉']
    assert entries[1]['titles'] == ['其他校内任课教师', '高工']
    assert entries[2]['titles'] == ['其他校内任课教师']
    assert all(literal_quotes(html, entries))


def test_tsinghua_all_series_include_non_table_members():
    html = """<div class="content">
    <div class="cont_item"><h2>教研系列</h2><table><tr><td class="title">神经工程</td><td><ul><li><a href="Person?perId=1">高小榕</a></li></ul></td></tr></table></div>
    <div class="cont_item"><h2>教学系列</h2><div class="name_list"><ul><li><a href="Person?perId=2">宫琴</a></li></ul></div></div>
    <div class="cont_item"><h2>研究系列</h2><div class="name_list"><ul><li><a href="Person?perId=3">李 睿</a></li></ul></div></div>
    <div class="cont_item"><h2>实验技术系列</h2><div class="name_list"><ul><li><a href="Person?perId=4">丁辉</a></li></ul></div></div>
    </div><footer><a href="Person?perId=99">无关人员</a>教授</footer>"""
    entries = F.tsinghua_bme_person_table(html)
    assert [e['name_listed'] for e in entries] == ['高小榕', '宫琴', '李睿', '丁辉']
    assert [e['titles'] for e in entries] == [['教研系列'], ['教学系列'], ['研究系列'], ['实验技术系列']]
    assert entries[0]['division'] == '神经工程'
    assert all(e['division'] is None for e in entries[1:])
    assert all(literal_quotes(html, entries))


def test_insc_preceding_rank_bands_use_own_literal_heading():
    html = '<div class="box_detail"><p>正高（按姓氏拼音排序）：</p><p>毕军、段海新</p><p>副高（按姓氏拼音排序）：</p><p>安长青、包丛笑</p></div>'
    entries = F.tsinghua_banded_text(html)
    assert [(e['name_listed'], e['titles']) for e in entries] == [('毕军', ['正高']), ('段海新', ['正高']), ('安长青', ['副高']), ('包丛笑', ['副高'])]
    assert all(literal_quotes(html, entries))

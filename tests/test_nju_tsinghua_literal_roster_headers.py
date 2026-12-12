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


def test_nju_mixed_rank_heading_remains_context():
    html = '<div class="con_title">副教授、高级工程师</div><table><tr><td><a href="/x">王金庆</a></td></tr></table>'
    entry, = F.nju_software_szdw(html)
    assert entry['titles'] == []
    assert entry['division'] == '副教授、高级工程师'
    assert literal_quotes(html, [entry])[0]


def test_nju_postdoctoral_heading_keeps_role_qualifier():
    html = '<div class="con_title">研究系列（博士后）人员（按姓氏笔画排序）</div><table><tr><td><a href="/x">程紫峰</a></td></tr></table>'
    entry, = F.nju_software_szdw(html)
    assert entry['titles'] == ['研究系列（博士后）人员']
    assert literal_quotes(html, [entry]) == ['程紫峰 [...] 研究系列（博士后）人员']


def test_tsinghua_spaced_names_and_printed_roles_are_literal():
    examples = [
        (F.tsinghua_au_old_list, '<div class="box_detail"><p>系统研究所</p><table><tr><td><div><a href="/x">吴 澄</a></div><div>教授</div></td></tr></table></div>'),
        (F.tsinghua_cs_old_list, '<div class="box_detail"><h1>计算机软件研究所</h1><li><p>正高：<a href="/x">冯 铃</a></p></li></div>'),
        (F.tsinghua_me_zh, '<a word="中级" title="庞　媛" href="/x">庞　媛</a>'),
        (F.tsinghua_me_en, '<h2 class="sz_tit">Professor</h2><li class="ss"><a title="Zhipeng Cai" href="/x">Zhipeng Cai</a></li>'),
        (F.tsinghua_math_bands, '<div class="post">教 授</div><dl><dd><a href="/x">张 三</a></dd></dl>'),
        (F.tsinghua_sw_old_list, '<div id="s2_right_con"><p><strong>教授</strong></p><p><a href="/x">孙 家广</a></p></div>'),
        (F.tsinghua_ee_text, '<div>图片列表 通信研究所 教 授： 陈巍 讲 师： 甘霖 版权所有</div>'),
        (F.tsinghua_banded_text, '<div class="box_detail"><p>通信研究所</p><p>院 士： 陆建华</p></div>'),
    ]
    for parser, html in examples:
        entries = parser(html)
        assert entries
        assert all(literal_quotes(html, entries)), parser.__name__

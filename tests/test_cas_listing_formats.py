"""CAS computing-institute rank pages (CASIA thumbnails 2016-2024, ISCAS free-text name runs 2016-2026): shapes copied from Wayback captures."""
import listing_formats as F

CASIA = """<html><head><title>研究员(正高级工程师)----中国科学院自动化研究所</title></head><body>
<div class="wrap-main"><h2><span>研究员(正高级工程师）</span></h2><div class="wrap-right piclist"><div class="row">
<div class="col-sm-6 col-md-3"><div class="thumbnail" align="center"><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t20090804_2310530.html"><img src="x.jpg"/></a>
<h5><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t20090804_2310530.html" target="_blank">曹志强</a></h3></div></div>
<div class="col-sm-6 col-md-3"><div class="thumbnail" align="center"><h5><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t20090804_2310482.html">常 红星</a></h3></div></div>
</div></div></div></body></html>"""

ISCAS = ('<html><head><title>研究员（正高级工程师）----软件研究所</title></head><body><div id="xlmain"><div class="text nrhei"><div class="TRS_Editor">'
         '<style type="text/css">.TRS_Editor P{margin:0}</style>'
         '<div><p>　　<font><strong>研究员（排名不分先后）</strong>&nbsp;</font></p>'
         '<p>　  王\xa0 青 \xa0沈一栋\xa0 王文成\xa0 张\xa0 健\xa0 李昂生\xa0 黄 \xa0涛</p>'
         '<p>　　李玉成\xa0 操云甫\xa0\xa0吴\xa0 健\xa0 Kapur deepak\xa0 levy jean-Jacques</p></div></div></div></div></body></html>')


def test_casia_thumbnails_read_name_rank_and_profile():
    rows = F.FORMATS['cas_thumbs'][0](CASIA)
    assert [r['name_listed'] for r in rows] == ['曹志强', '常红星']
    assert rows[0]['titles'] == ['研究员(正高级工程师）'] and rows[0]['profile'].endswith('t20090804_2310530.html')
    assert F.FORMATS['cas_thumbs'][1].search(CASIA)


def test_iscas_text_names_pair_single_characters():
    rows = F.FORMATS['cas_text_names'][0](ISCAS)
    names = [r['name_listed'] for r in rows]
    assert names == ['王青', '沈一栋', '王文成', '张健', '李昂生', '黄涛', '李玉成', '操云甫', '吴健', 'Kapur deepak', 'levy jean-Jacques']
    assert rows[0]['titles'] == ['研究员（正高级工程师）']


def test_formats_are_not_autodetected_for_text_pages():
    assert F.parse(ISCAS)[0] != 'cas_text_names'


PAGER = ("<div class=\"thumbnail\"><h5><a href=\"x\">曹志强</a></h3></div><nav><ul class=\"pagination\"><div id=\"pager\">"
         "<span class=\"common inactive\">共9页</span>&nbsp;&nbsp;<span id='pagenav_0' class=\"common active\">1</span>"
         "<a id='pagenav_1' class=\"common inactive\"target='_self' href='index_1.html'>2</a></div></ul></nav>")


def test_casia_trs_pager_is_paged_and_lists_every_page():
    assert F.is_paged(PAGER) and not F.is_paged(CASIA)
    links = F.page_links(PAGER, 'http://www.ia.cas.cn/rcjy/zgjgwry/')
    assert sorted(links) == list(range(1, 9)) and links[1] == 'http://www.ia.cas.cn/rcjy/zgjgwry/index_1.html'
    assert links[8].endswith('/index_8.html')
    assert F.page_links(PAGER, 'http://www.ia.cas.cn/rcjy/zgjgwry/index_3.html')[2] == 'http://www.ia.cas.cn/rcjy/zgjgwry/index_2.html'


ICT_OLD = ("<html><head><title>研究员----中国科学院计算技术研究所</title></head><body><table><tr>"
           "<td><a href='http://sourcedb.ict.cas.cn/cn/jssrck/200909/t20090917_2496639.html'><img src='p.jpg'/></a></td></tr>"
           "<tr><td><a href=\"http://sourcedb.ict.cas.cn/cn/jssrck/200909/t20090917_2496639.html\">胡瑜</a></td>"
           "<td><a href=\"http://sourcedb.ict.cas.cn/cn/jssrck/201011/t20101123_3028148.html\">纪雯</a></td></tr></table>"
           "共3页&nbsp;<span>1</span><a href='index_1.html'>2</a><a href='index_2.html'>3</a></body></html>")

ICT_NEW = ("<html><head><title>研究员（正高级工程师）--中国科学院计算技术研究所</title></head><body><ul>"
           "<li class=\"col-md-2 avatar-box clearfix\"><div><h5><a class=\"imaboxh5a\" href=\"../../sourcedb/cn/jssrck/201709/t1.html\">"
           "<img src=\"p.jpg\" /><a href=\"../../sourcedb/cn/jssrck/201709/t1.html\">冯洋</a></a></h5></div></li>"
           "<li class=\"avatar-box\"><h5><a class=\"imaboxh5a\" href=\"t2.html\"><img src=\"q.jpg\" /><a href=\"t2.html\">高林</a></a></h5></li></ul>"
           "<div id=\"pager\"><span class=\"temp02-page\">共4页</span><a href='index_1.html'>2</a></div></body></html>")


def test_ict_old_table_and_new_avatars():
    old = F.FORMATS['cas_ict_table'][0](ICT_OLD)
    assert [r['name_listed'] for r in old] == ['胡瑜', '纪雯'] and old[0]['titles'] == ['研究员']
    new = F.FORMATS['cas_ict_avatars'][0](ICT_NEW)
    assert [r['name_listed'] for r in new] == ['冯洋', '高林'] and new[0]['titles'] == ['研究员（正高级工程师）']
    assert F.FORMATS['cas_ict_avatars'][1].search(ICT_NEW)
    assert F.is_paged(ICT_OLD) and F.is_paged(ICT_NEW)
    assert sorted(F.page_links(ICT_NEW, 'http://www.ict.cas.cn/yjdw/yjy2020/')) == [1, 2, 3]


CASIA_NEW = ("<html><head><title>研究员(正高级工程师)----中国科学院自动化研究所</title></head><body><ul>"
             "<li class=\"col-25\"><a class=\"db\" href=\"./202404/t20240422_7129799.html\" title=\"范国梁\"><div class=\"img-boxs\"><img src=\"a.jpg\"/></div><div class=\"name\">范国梁</div></a></li>"
             "<li class=\"col-25\"><a class=\"db\" href=\"./202404/t20240425_7131796.html\" title=\"高晋\"><div class=\"name\">高晋</div></a></li></ul>"
             "<div id=\"pages\"><div class=\"pages\"><span>1</span><a href='index_1.html'>2</a></div>"
             "<span id=\"more\" data-page=\"0\" data-pagecount=\"7\">查看更多</span></div></body></html>")


def test_casia_new_name_cards_and_pager():
    rows = F.FORMATS['cas_name_cards'][0](CASIA_NEW)
    assert [r['name_listed'] for r in rows] == ['范国梁', '高晋'] and rows[0]['titles'] == ['研究员(正高级工程师)']
    assert F.is_paged(CASIA_NEW) and sorted(F.page_links(CASIA_NEW, 'https://ia.cas.cn/rcdw/yjy/')) == [1, 2, 3, 4, 5, 6]


ISCAS_TABLE = ('<html><head><title>研究员（正高级工程师）----中国科学院软件研究所</title></head><body><div id="xlmain"><div class="text nrhei"><div class=TRS_Editor>'
               '<font size="3">研究员(正高级工程师)（排名不分先后）</font><br /><table><tbody><tr>'
               '<td><font>陈&nbsp; 峰</font></td><td><font>邓小明</font></td><td><font>Georgios&nbsp;Barmpalias</font></td><td>&nbsp;</td></tr>'
               '</tbody></table></div></div></div></body></html>')

CASIA_2016 = ('<html><head><title>研究员----自动化研究所</title></head><body><table><tr><td class="blue14b"><script>var title = "研究队伍"; document.write(title);</script></td></tr>'
              '<tr><td class="blue14b">研究员(正高级工程师）</td></tr><tr>'
              '<td><table><tr><td><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t1.html"><img src="p.jpg"/></a></td></tr>'
              '<tr><td><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t1.html">常红星</a></td></tr></table></td>'
              '<td><a href="http://sourcedb.ia.cas.cn/cn/iaexpert/200908/t2.html">程健</a></td></tr></table></body></html>')


def test_iscas_table_era_reads_one_name_per_cell():
    rows = F.FORMATS['cas_td_names'][0](ISCAS_TABLE)
    assert [r['name_listed'] for r in rows] == ['陈峰', '邓小明', 'Georgios Barmpalias']
    assert rows[0]['titles'] == ['研究员（正高级工程师）']
    assert [r['name_listed'] for r in F.FORMATS['cas_iscas_names'][0](ISCAS_TABLE)] == ['陈峰', '邓小明', 'Georgios Barmpalias']
    assert len(F.FORMATS['cas_iscas_names'][0](ISCAS)) == 11


def test_casia_2016_table_reads_sourcedb_text_links_only():
    rows = F.FORMATS['cas_sourcedb_cards'][0](CASIA_2016)
    assert [r['name_listed'] for r in rows] == ['常红星', '程健']
    assert rows[0]['titles'] == ['研究员(正高级工程师）'] and rows[0]['profile'].endswith('t1.html')
    assert len(F.FORMATS['cas_casia_old'][0](CASIA)) == 2 and len(F.FORMATS['cas_casia_old'][0](CASIA_2016)) == 2


UCAS = ('<html><body><form><div class="b-pagecontent "><ul class="b-listphoto b-listimg" ><!-- comment -->'
        '<li><a class="bl-photo" href="/index.php/zh-CN/people/2283-huang-qingming2"><img src="a.jpg"/></a>'
        '<div class="bl-bar"><a class="bl-link" href="/index.php/zh-CN/people/2283-huang-qingming2"> HUANG Qingming </a></div>'
        '<div class="bl-info">Post: Executive Dean, Professor</div><div class="bl-info">Research Area: Computer Vision</div></li>'
        '<li><div class="bl-bar"><a class="bl-link" href="/index.php/zh-CN/people/2282-zhang-yuqing">ZHANG Yuqing</a></div>'
        '<div class="bl-info">Post: Vice Dean, Professor</div></li></ul></div></form></body></html>')


def test_ucas_joomla_list_reads_name_and_post():
    rows = F.FORMATS['cas_ucas_joomla'][0](UCAS)
    assert [r['name_listed'] for r in rows] == ['HUANG Qingming', 'ZHANG Yuqing']
    assert rows[0]['titles'] == ['Executive Dean, Professor'] and rows[1]['profile'].endswith('2282-zhang-yuqing')
    assert F.FORMATS['cas_ucas_joomla'][1].search(UCAS)


IIE_SUP = ('<html><body><div id="xlmain"><p><strong>信息工程研究所招生导师列表</strong></p><p><strong>密码理论与技术研究室</strong></p>'
           '<p><strong>博导：</strong><span>邓</span><span>燚</span><span>、胡磊、林东岱（共3人）</span></p>'
           '<p><strong>硕导：</strong>陈天宇、顾小卓（2人）</p><p><strong>数据安全研究室</strong></p><p><strong>博导：</strong>陈驰（共1人）</p></div></body></html>')


def test_iie_supervisor_list_reads_names_kind_and_room():
    rows = F.FORMATS['cas_iie_supervisors'][0](IIE_SUP)
    assert [(r['name_listed'], r['titles'][0], r['division']) for r in rows] == [
        ('邓燚', '博导', '密码理论与技术研究室'), ('胡磊', '博导', '密码理论与技术研究室'), ('林东岱', '博导', '密码理论与技术研究室'),
        ('陈天宇', '硕导', '密码理论与技术研究室'), ('顾小卓', '硕导', '密码理论与技术研究室'), ('陈驰', '博导', '数据安全研究室')]


IIE_TABLE = ('<html><body><div id="zoom"><table><tr><td>姓名</td><td>专业技术职务</td><td>导师类别</td><td>方向</td></tr>'
             '<tr><td colspan="5">第一研究室</td></tr><tr><td>林东岱</td><td>研究员</td><td>博导</td><td>密码</td><td>x@iie.ac.cn</td></tr>'
             '<tr><td>杨义先</td><td>教授</td><td>客座博导</td><td>网络</td><td></td></tr></table></div></body></html>')


def test_iie_2017_supervisor_table_reads_rank_kind_and_room():
    rows = F.FORMATS['cas_iie_supervisor_table'][0](IIE_TABLE)
    assert [(r['name_listed'], r['titles'], r['division']) for r in rows] == [
        ('林东岱', ['研究员', '博导'], '第一研究室'), ('杨义先', ['教授', '客座博导'], '第一研究室')]


def test_iie_2021_supervisor_url_accepts_its_earlier_table_layout():
    rows = F.parse(IIE_TABLE, 'cas_iie_supervisors')[1]
    assert [(r['name_listed'], r['titles'], r['quote_parts']) for r in rows] == [
        ('林东岱', ['研究员', '博导'], ['林东岱', '研究员', '博导']),
        ('杨义先', ['教授', '客座博导'], ['杨义先', '教授', '客座博导']),
    ]
    assert 'x@iie.ac.cn' not in str(rows)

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

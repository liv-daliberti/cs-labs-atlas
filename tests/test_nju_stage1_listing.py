from tools import listing_formats as L

CS_MAIN = '''<html><head><title>师资队伍</title></head><body><li class="col_title"><h2>师资队伍</h2></li>
<ul class="wp_subcolumn_list"><li><h3 class="sublist_title"><a href="/2639/list.htm" title="教授"><span>教授</span></a>
<a class="morelink" title="浏览更多">more</a></h3>
<ul><li><span class='Article_Index'>1</span><span class='Article_Title'><a href='/a/page.htm' title='吕建 (院士、博导)'>吕建 (院士、博导)</a></span></li>
<li><span class='Article_Index'>2</span><span class='Article_Title'><a href='/b/page.htm' title='黄 皓 (博导)'>黄 皓 (博导)</a></span></li></ul></li>
<li><h3 class="sublist_title"><a href="/2640/list.htm" title="准长聘"><span>准长聘</span></a></h3>
<ul><li><span class='Article_Title'><a href='/c/page.htm' title=' 时清凯（准聘副教授、博导）'> 时清凯（准聘副教授、博导）</a></span></li>
<li><span class='Article_Title'><a href='/d/page.htm' title='柏文阳'>柏文阳</a></span></li></ul></li></ul></body></html>'''

CATEGORY_ONLY = '''<title>副教授</title><li class="col_title"><h2>副教授</h2></li>
<ul><li><span class='Article_Title'><a href='/x/page.htm' title='吴 楠 (博士)'>吴 楠 (博士)</a></span></li></ul>'''

AI = '''<h3 class="sublist_title"><a href="/18540/list.htm" title="教师"><span>教师</span></a></h3>
<ul><li><span class="news_title"><a href='/_redirect?a=1' title='周志华（教授）'>周志华（教授）</a></span></li>
<li><span class="news_title"><a href='https://ai.nju.edu.cn/K/' title=' Kai Ming Ting (教授）'> Kai Ming Ting (教授）</a></span></li></ul>
<h3 class="sublist_title"><a href="/18541/list.htm" title="行政管理人员"><span>行政管理人员</span></a></h3>
<ul><li><span class="news_title"><a href='/_redirect?a=2' title='陈颖'>陈颖</a></span></li></ul>'''

SOFT = '''<div class="con_title">教授（按姓氏笔画排序）</div><table><tbody><tr>
<td><a href="http://software.nju.edu.cn//a/index.html">张  贺</a></td>
<td><a href="http://software.nju.edu.cn//b/index.html">马晓星</a>（兼职博导）</td></tr></tbody></table>
<div class="con_title">准聘助理教授（按姓氏笔画排序）</div><table><tbody><tr>
<td><a href="http://software.nju.edu.cn//c/index.html">王慧妍</a></td></tr></tbody></table>'''


def rows(fn, html):
    return [(r['name_listed'], r['titles']) for r in fn(html)]


def test_name_tags():
    assert L._nju_split_name('吴 楠 (博士)') == ('吴楠', [])
    assert L._nju_split_name('左志强（长聘副教授、博导）') == ('左志强', ['长聘副教授'])
    assert L._nju_split_name(' Kai Ming Ting (教授）') == ('Kai Ming Ting', ['教授'])


def test_cs_main_headings_and_tags():
    assert rows(L.nju_webplus_lists, CS_MAIN) == [
        ('吕建', ['教授']), ('黄皓', ['教授']), ('时清凯', ['准长聘', '准聘副教授']), ('柏文阳', ['准长聘'])]
    assert L.nju_webplus_lists(CS_MAIN)[0]['profile'] == '/a/page.htm'


def test_category_page_without_headings_uses_column_title():
    assert rows(L.nju_webplus_lists, CATEGORY_ONLY) == [('吴楠', ['副教授'])]


def test_ai_keeps_administrators_under_their_own_heading():
    assert rows(L.nju_webplus_lists, AI) == [
        ('周志华', ['教师', '教授']), ('Kai Ming Ting', ['教师', '教授']), ('陈颖', ['行政管理人员'])]


def test_software_table_headings_and_adjunct_tags():
    assert rows(L.nju_software_szdw, SOFT) == [
        ('张贺', ['教授']), ('马晓星', ['教授', '兼职博导']), ('王慧妍', ['准聘助理教授'])]


def test_is_teacher_json_rank_and_quote():
    doc = '{"total":2,"data":[{"columnId":1,"siteId":786,"exField2":"教授","title":"谭铁牛"},{"columnId":2,"siteId":786,"exField2":"行政管理人员","title":"某某"}]}'
    got = L.nju_is_teacher_json(doc)
    assert [(r['name_listed'], r['titles']) for r in got] == [('谭铁牛', ['教授']), ('某某', ['行政管理人员'])]
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location('json_people_nju', Path(__file__).resolve().parents[1].joinpath('listings', 'scripts', 'json_people.py'))
    json_people = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(json_people)
    assert json_people.blocks(doc.encode()) == [['b', '谭铁牛'], ['b', '教授'], ['b', '某某'], ['b', '行政管理人员']]
    assert L.nju_is_teacher_json('<html>not json</html>') == []


JOOMLA = '''<div class="article-content"><p style="text-align: center"><strong>应用软件工程专业博士生导师</strong></p>
<table><tbody><tr><td>陈道蓄（教授）</td><td><a href="/luobin/">骆　斌</a>（教授）</td><td>&nbsp;</td></tr></tbody></table>
<p><strong>其他校内任课教师</strong></p><table><tbody><tr><td>王金庆（高工）</td><td>丁二玉</td></tr></tbody></table></div>'''


def test_software_joomla_article_cells():
    got = L.nju_software_joomla_faculty(JOOMLA)
    assert [(r['name_listed'], r['titles']) for r in got] == [
        ('陈道蓄', ['应用软件工程专业博士生导师', '教授']), ('骆斌', ['应用软件工程专业博士生导师', '教授']),
        ('王金庆', ['其他校内任课教师', '高工']), ('丁二玉', ['其他校内任课教师'])]
    assert got[1]['profile'] == '/luobin/'

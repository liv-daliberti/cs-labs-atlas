"""HUST listing formats: fixtures are rows cut from real stored Wayback captures (cs.hust.edu.cn/teacher/index 20160516, szdw/szll.htm 20200204,
szdw/jsml/axmpyszmlb.htm, cse.hust.edu.cn/szdw/js.htm, szdw/xxaqx.htm 20240527). Contact cells never come back (the fixtures keep them as `person@hust.edu.cn` / empty)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

TABLE_2016 = ('<table class="table_szdw1">\n<tr><th width="21%">教师姓名</th><th width="21%">职&nbsp;&nbsp;&nbsp;称</th><th width="24%">电话</th><th width="34%">电邮</th></tr>\n'
              '<tr><td  height="25" colspan="4" align="left" bgcolor="#FFFFFF" ><FONT>B<a name="B" id="B" /></a></FONT></td></tr><tr>\n'
              '\t<td  height="25" align="left"  ><a href="/teacher/detail?id=814&dp=0" >班鹏新</a></td>\n\t<td  height="25" align="left"  >讲师</td>\n'
              '\t<td  height="25" align="left"  ></td>\n\t<td  height="25" align="left"  >person@hust.edu.cn</td>\n</tr>'
              '<tr><td  height="25" colspan="4" align="left" bgcolor="#FFFFFF" ><FONT>C<a name="C" id="C" /></a></FONT></td></tr><tr>\n'
              '\t<td  height="25" align="left"  ><a href="/teacher/detail?id=817&dp=0" >陈汉华</a></td>\n\t<td  height="25" align="left"  >教授</td>\n'
              '\t<td  height="25" align="left"  ></td>\n\t<td  height="25" align="left"  >person@hust.edu.cn</td>\n</tr><tr>\n'
              '\t<td  height="25" align="left"  ><a href="/teacher/detail?id=850&dp=0" >黄清</a></td>\n\t<td  height="25" align="left"  >高级工</td>\n'
              '\t<td  height="25" align="left"  ></td>\n\t<td  height="25" align="left"  >person@hust.edu.cn</td>\n</tr></table>')

SZLL_2020 = ('<table class="table table-hover"><thead><tr class="info"><th width="21%">教师姓名</th><th width="21%">职称</th><th width="24%">电话</th><th width="34%">电邮</th></tr></thead><tbody>'
             '<tr class="tr-box" id="line_u5_0">\r\n<td><a href="http://faculty.hust.edu.cn/hekun/zh_CN/index.htm" title="何琨" target="_blank">何琨</a></td>\r\n'
             '<td>教授</td>\r\n<td></td>\r\n<td>person@hust.edu.cn</td>\r\n</tr>'
             '<tr class="tr-box" id="line_u5_2">\r\n<td><a href="http://faculty.hust.edu.cn/zyshao/zh_CN/index.htm" title="邵志远" target="_blank">邵志远</a></td>\r\n'
             '<td>副教授</td>\r\n<td></td>\r\n<td>person@hust.edu.cn</td>\r\n</tr></tbody></table>'
             '<TD nowrap align="left" width="1%" id="fanye203766">共140条&nbsp;&nbsp;1/7&nbsp;</td><a href="szll/6.htm" class="Next">下页</a>')

NAME_INDEX = ('<div class="munu_js" id="B"><h6>B</h6>\r\n<div class="js_bt">\r\n<ul>\r\n'
              '<li><a href="http://faculty.hust.edu.cn/banpengxin/zh_CN/index.htm" target="_blank">班鹏新</a></li>\r\n</ul>\r\n</div></div>\r\n'
              '<div class="munu_js" id="C"><h6>C</h6>\r\n<div class="js_bt">\r\n<ul>\r\n'
              '<li><a href="http://faculty.hust.edu.cn/caoqiang/zh_CN/index.htm" target="_blank">曹强</a></li>\r\n'
              '<li><a href="http://faculty.hust.edu.cn/chen/zh_CN/index.htm" target="_blank">陈汉华</a></li>\r\n</ul>\r\n</div></div>')

CSE = ('<h3 class="page_tit">\r\n\r\n教授</h3>\r\n<div class="f_list"><ul class="tab_tit"><li><a href="wlkjaqx.htm" title="网络空间安全系" target="_blank">网络空间安全系</a></li></ul>'
       '<div class="team_list"><ul> <li><a href="http://faculty.hust.edu.cn/luokai1/zh_CN/index/1037433/list/index.htm" target="_blank">罗锴</a></li>'
       ' <li><a href="http://faculty.hust.edu.cn/hust_jt/zh_CN/index.htm" target="_blank">江涛</a></li> </ul></div></div>')

CSE_2020_EMPTY = ('<h3 class="page_tit">\n\n\n\n教授</h3><ul class="tab_tit"><li class="hover"><a href="js.htm" title="教授" target="_blank">教授</a></li></ul>'
                  '<div class="team_list">\n\n<script language="javascript" src="/system/resource/js/centerCutImg.js"></script><ul>\n \n</ul></div>')

CSE_DEPT_2024 = ('<h3 class="page_tit">\n\n\n\n信息安全系</h3>\n <div class="f_list">\n <div class="teacher">\n <dl>\n <dt><h1>教授/研究员（姓氏首字母排序）</h1></dt>\n'
                 ' <dd class="clearfix"><ul>\n <li><a href="http://faculty.hust.edu.cn/DENGXIANJUN/zh_CN/index.htm" target="_blank" title="邓贤君">邓贤君</a></li>\n'
                 ' <li><a href="http://faculty.hust.edu.cn/luhongwei/zh_CN/index.htm" target="_blank" title="鲁宏伟">鲁宏伟</a></li>\n</ul></dd>\n </dl>\n <dl>\n'
                 ' <dt><h1>副教授/副研究员（姓氏首字母排序）</h1></dt>\n <dd class="clearfix"><ul>\n'
                 ' <li><a href="../info/1191/3563.htm" target="_blank" title="李珍">李珍</a></li>\n</ul></dd>\n </dl></div></div>')


def pairs(fn, html):
    return [(e['name_listed'], e['titles']) for e in fn(html)]


def test_2016_table_skips_letter_rows_and_keeps_staff_titles():
    assert pairs(F.hust_cs_title_table, TABLE_2016) == [('班鹏新', ['讲师']), ('陈汉华', ['教授']), ('黄清', ['高级工'])]
    e = F.hust_cs_title_table(TABLE_2016)[0]
    assert e['profile'] == '/teacher/detail?id=814&dp=0' and e['quote_parts'] == ['班鹏新', '讲师']
    assert 'hust.edu.cn' not in ' '.join(e['quote_parts'])


def test_szll_rows_and_detection():
    assert pairs(F.hust_cs_title_table, SZLL_2020) == [('何琨', ['教授']), ('邵志远', ['副教授'])]
    assert F.hust_cs_title_table(SZLL_2020)[0]['profile'].startswith('http://faculty.hust.edu.cn/hekun/')
    assert F.FORMATS['hust_cs_title_table'][1].search(SZLL_2020) and F.FORMATS['hust_cs_title_table'][1].search(TABLE_2016)


def test_name_index_has_names_only():
    got = F.hust_cs_name_index(NAME_INDEX)
    assert [(e['name_listed'], e['titles']) for e in got] == [('班鹏新', []), ('曹强', []), ('陈汉华', [])]
    assert got[0]['division'] == '教师名录'


def test_hust_placeholder_links_preserve_people_and_roles_without_person_pointers():
    # The stored 2022 name index literally prints this href="#" for 熊正大.
    index = '<div class="munu_js"><ul><li><a href="#" target="_blank">熊正大</a></li></ul></div>'
    got = F.hust_cs_name_index(index)
    assert [(e['name_listed'], e['titles'], e['profile']) for e in got] == [('熊正大', [], None)]
    table = '<table><tr><td><a href="#">熊正大</a></td><td>讲师</td></tr></table>'
    got = F.hust_cs_title_table(table)
    assert [(e['name_listed'], e['titles'], e['profile']) for e in got] == [('熊正大', ['讲师'], None)]
    assert got[0]['quote_parts'] == ['熊正大', '讲师']


def test_cse_team_list_takes_rank_from_heading():
    got = F.hust_cse_team_list(CSE)
    assert [(e['name_listed'], e['titles'], e['quote_parts']) for e in got] == [
        ('罗锴', ['教授'], ['罗锴', '教授']), ('江涛', ['教授'], ['江涛', '教授'])]


def test_cse_archived_2020_page_is_empty():
    assert F.hust_cse_team_list(CSE_2020_EMPTY) == []


def test_cse_department_pages_split_ranks_and_drop_sort_note():
    got = F.hust_cse_dept_ranks(CSE_DEPT_2024)
    assert [(e['name_listed'], e['titles'], e['division']) for e in got] == [
        ('邓贤君', ['教授/研究员'], '信息安全系'), ('鲁宏伟', ['教授/研究员'], '信息安全系'), ('李珍', ['副教授/副研究员'], '信息安全系')]
    assert got[0]['quote_parts'] == ['邓贤君', '教授/研究员（姓氏首字母排序）']
    assert got[2]['profile'] == '../info/1191/3563.htm'

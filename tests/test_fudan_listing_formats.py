"""Fudan School of Computer Science faculty-listing formats. Fixtures are cut from real stored Wayback captures of cs.fudan.edu.cn:
?page_id=351 (20180922, roster table), ?cat=132 (20170606, pinyin list), 24826/list.htm (20211208, Webplus pinyin list) and zzjs_39692/list.htm
(20250624, JavaScript shell). The pages print names (and in 2016-2019 a title); no contact line is ever returned."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

T351='<table width="471" border="1" cellspacing="0" cellpadding="0">\n<tbody>\n<tr>\n <td width="157" height="16">姓名/Name</td>\n <td width="157">职称/Title</td>\n <td width="157">导师类型/Advisor Type</td>\n</tr>\n<tr>\n <td width="157" height="16"><a name="CLabel"></a><a href="http://www.cs.fudan.edu.cn/?page_id=1765" target="_blank">曹袖</a> /Xiu Cao</td>\n <td width="157">高级工程师/Senior Engineer</td>\n <td width="157">硕导/Master Advisor</td>\n</tr>\n<tr>\n <td width="157" height="30"><a href=" http://www.cs.fudan.edu.cn/?page_id=2402" target="_blank">曹瑜</a> /Yu Cao</td>\n <td width="157">助理研究员/Assistant Researcher</td>\n<td width="157"></td>\n</tr>\n<tr>\n <td width="157" height="16"><a href="http://www.cs.fudan.edu.cn/?page_id=2918" target="_blank">陈辰</a> /Chen Chen</td>\n <td width="157">讲师/Lecturer</td>\n <td width="157">专业学位硕导/Master Advisor for Specialty Degree</td>\n</tr>\n<tr>\n <td width="157" height="16">陈工/Gong Chen</td>\n <td width="157">工程师/Engineer</td>\n<td width="157"></td>\n</tr>\n<tr>\n <td width="157" height="16">陈海洪/Haihong Chen</td>\n <td width="157">工程师/Engineer</td>\n<td width="157"></td>\n</tr>\n</tbody></table>'
TCAT='<dl class="ui-tch-dl"><dt class="ui-btmline "><span></span>C</dt><dd>\n                            <a href="javascript:return void();">从美慧</a>\n                            \n                            <a href="javascript:return void();">崔新义</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=2402">曹瑜</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1765">曹袖</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1786">池明旻</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=2896">陈伟男</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=2119">陈利锋</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=2927">陈学青</a>\n                            \n                            <a href="javascript:return void();">陈工</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1772">陈彤兵</a>\n                            \n                            <a href="javascript:return void();">陈海洪</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=10343">陈翌佳</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=3024">陈荣华</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=2918">陈辰</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=10468">陈阳</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1781">陈雁秋</a>\n                            </dd><dt class="ui-btmline "><span></span>D</dt><dd>\n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1804">丁向华</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=11777">丁素芬</a>\n                            \n                            <a href="http://www.cs.fudan.edu.cn/?page_id=1791">戴开宇</a>\n                            \n                            <a href="javascript:return void();">董羡</a>\n                            </dd></dd></dl>'
TWP='<div class="item-tit item-tit2">\n                            \t<div class="tit">拼音排序</div>\n                            </div>\n                            <div class="ui-tch">\n                                <div frag="窗口6" portletmode="simpleList">\n                                  <div id="wp_news_w6"> \n \n<ul class="wp_subcolumn_list"> \n     <li class="wp_sublist sublist-1"> \n         <h3 class="sublist_title"> \n             <a href="/25886/list.htm" title="C" childColumnId="25886"><span class="subcolumn-name">C</span></a> \n             <a class="morelink" href="/25886/list.htm" target="_blank" title="浏览更多"><span class="moretext"><img src="/_js/_portletPlugs/simpleNews/css/icon_more_3.gif" /></span></a> \n         </h3> \n         \t\t\t\t\t\n                                        <ul class="news_list list2 clearfix">\n                                            \n                                            <li class="news n1 clearfix">\n                                                <div class="news_title"><a href=\'/3f/f5/c25886a278517/page.htm\' target=\'_blank\' title=\'曹袖\'>曹袖</a></div>\n                                            </li>\n                                            \n                                            <li class="news n2 clearfix">\n                                                <div class="news_title"><a href=\'/3f/f4/c25886a278516/page.htm\' target=\'_blank\' title=\'曹瑜\'>曹瑜</a></div>\n                                            </li>\n                                            \n                                            <li class="news n3 clearfix">\n                                                <div class="news_title"><a href=\'javascript:return void();\' target=\'_self\' title=\'柴洪峰\'>柴洪峰</a></div>\n                                            </li>\n                                            \n                                            <li class="news n4 clearfix">\n                                                <div class="news_title"><a href=\'/3f/f3/c25886a278515/page.htm\' target=\'_blank\' title=\'陈碧欢\'>陈碧欢</a></div>\n                                            </li>\n                                            \n                                            <li class="news n5 clearfix">\n                                                <div class="news_title"><a href=\'/3f/f2/c25886a278514/page.htm\' target=\'_blank\' title=\'陈辰\'>陈辰</a></div>\n                                            </li>\n                                            \n                                            <li class="news n6 clearfix">\n                                                <div class="news_title"><a href=\'javascript:return void();\' target=\'_self\' title=\'陈海洪\'>陈海洪</a></div>\n                                            </li>\n                                            \n                                            <li class="news n7 clearfix">\n                                                <div class="news_title"><a href=\'/3f/f1/c25886a278513/page.htm\' target=\'_blank\' title=\'陈静静\'>陈静静</a></div>\n                                            </li>\n                                            \n                                            <li class="news n8 clearfix">\n                                                <div class="news_title"><a href=\'/3f/ef/c25886a278511/page.htm\' target=\'_blank\' title=\'陈利锋\'>陈利锋</a></div>\n                                            </li>\n                                            \n                                            <li class="news n9 clearfix">\n                                                <div class="news_title"><a href=\'/3f/ee/c25886a278510/page.htm\' target=\'_blank\' title=\'陈荣华\'>陈荣华</a></div>\n                                            </li>\n                                            \n                                            <li class="news n10 clearfix">\n                                                <div class="news_title"><a href=\'/3f/ed/c25886a278509/page.htm\' target=\'_blank\' title=\'陈彤兵\'>陈彤兵</a></div>\n                                            </li>\n                                            \n                                            <li class="news n11 clearfix">\n                                                <div class="news_title"><a href=\'/3f/ec/c25886a278508/page.htm\' target=\'_blank\' title=\'陈伟男\'>陈伟男</a></div>\n                                            </li>\n                                            \n                                            <li class="news n12 clearfix">\n                                                <div class="news_title"><a href=\'/3f/eb/c25886a278507/page.htm\' target=\'_blank\' title=\'陈学青\'>陈学青</a></div>\n                                            </li>\n                                            \n                                            <li class="news n13 clearfix">\n                                                <div class="news_title"><a href=\'/3f/ea/c25886a278506/page.htm\' target=\'_blank\' title=\'陈雁秋\'>陈雁秋</a></div>\n                                            </li>\n                                            \n                                            <li class="news n14 clearfix">\n                                                <div class="news_title"><a href=\'/3f/e9/c25886a278505/page.htm\' target=\'_blank\' title=\'陈阳\'>陈阳</a></div>\n                                            </li>\n                                            \n                                            <li class="news n15 clearfix">\n                                                <div class="news_title"><a href=\'/3f/e8/c25886a278504/page.htm\' target=\'_blank\' title=\'陈翌佳\'>陈翌佳</a></div>\n                                            </li>\n                                            \n                                            <li class="news n16 clearfix">\n                                                <div class="news_title"><a href=\'/3f/e7/c25886a278503/page.htm\' target=\'_blank\' title=\'陈智能\'>陈智能</a></div>\n                                            </li>\n                                            \n                                            <li class="news n17 clearfix">\n                                                <div class="news_title"><a href=\'/3f/e6/c25886a278502/page.htm\' target=\'_blank\' title=\'池明旻\'>池明旻</a></div>\n                                            </li>\n                                            \n                                            <li class="news n18 clearfix">\n                                                <div class="news_title"><a href=\'javascript:return void();\' target=\'_self\' title=\'崔新义\'>崔新义</a></div>\n                                            </li>\n                                            \n                                        </ul><div class="clearfix"> </div>\n                                       </li> \n</ul> \n</div> \n<div id="wp_news_w6"> \n \n<ul class="wp_subcolumn_list"> \n     </ul></li></ul></div>'
TSHELL='v class="col_news_box">\n\t\t\t\t\t<div class="col_news_head">\n\t\t\t\t\t\t<ul class="col_metas clearfix" frag="窗口5" portletmode="simpleColumnAttri">\n\t\t\t\t\t\t   \n\t\t\t\t\t\t\t<li class="col_path"><span class="path_name">当前位置：</span><a href="/main.htm" target="_self">首页</a><span class=\'possplit\'>&nbsp;&nbsp;</span><a href="https://ai.fudan.edu.cn/zzjs_39692/list.htm" target="_self">师资队伍</a><span class=\'possplit\'>&nbsp;&nbsp;</span><a href="/zzjs_39692/list.htm" target="_self">在职教师</a></li>\n\t\t\t\t\t\t\t<li class="col_title"><h2>在职教师</h2></li>\n\t\t\t\t\t\t   \n\t\t\t\t\t\t</ul>\n\t\t\t\t\t</div>\n\t\t\t\t\t<div class="col_news_con" >\n\t\t\t\t\t\t<div class="col_news_list listcon">\n\t\t\t\t\t\t\t<div class="sudy_tab">\n\t\t\t\t\t\t\t      <ul class="tab_menu clearfix">\n\t\t\t\t\t\t\t           <li class="menu letter">按拼音</li>\n                                                                   \n\t\t\t\t\t\t               </ul> \n                                                               <ul class="tab_list">\n\t\t\t\t\t\t\t           <li class="box box1 letter">\n                                                                         <div class="letter let1 A"><div class="let_Tt"><span>A</span></div><ul class="let_con clearfix"></ul></div>\n                                                                         <div class="letter let1 B"><div class="let_Tt"><span>B</span></div><ul class="let_con clearfix"></ul></div>\n                                                      '


def test_roster_table_2018_names_and_titles():
    rows = F.fudan_cs_wp_roster_table(T351)
    assert [r['name_listed'] for r in rows] == ['曹袖', '曹瑜', '陈辰', '陈工', '陈海洪']
    assert rows[0]['titles'] == ['高级工程师/Senior Engineer'] and rows[0]['quote_name'] == '曹袖 /Xiu Cao'
    assert rows[0]['profile'].endswith('?page_id=1765') and rows[3]['profile'] is None
    assert not F.is_paged(T351)
    assert F.fudan_cs_any(T351) == rows


def test_pinyin_list_2017_keeps_pageless_names_without_profile():
    rows = F.fudan_cs_wp_pinyin(TCAT)
    names = [r['name_listed'] for r in rows]
    assert '从美慧' in names and '丁向华' in names and len(names) >= 18
    pageless = [r for r in rows if r['name_listed'] == '从美慧'][0]
    assert pageless['profile'] is None and pageless['titles'] == []
    assert any(r['profile'] and r['profile'].endswith('?page_id=2402') for r in rows)
    assert not F.is_paged(TCAT)
    assert F.fudan_cs_any(TCAT) == rows


def test_webplus_pinyin_list_2021():
    rows = F.fudan_cs_webplus_pinyin(TWP)
    assert len(rows) >= 10 and all(r['name_listed'] and r['titles'] == [] for r in rows)
    assert rows[0]['name_listed'] == '曹袖' and rows[0]['profile'].endswith('/page.htm')
    assert any(r['profile'] is None for r in rows)
    assert not F.is_paged(TWP)
    assert F.fudan_cs_any(TWP) == rows


def test_javascript_shell_parses_to_nothing():
    assert F.fudan_cs_any(TSHELL) == []
    assert '@' not in str(F.fudan_cs_any(T351)) and 'mailto' not in str(F.fudan_cs_any(TWP))


def test_wordpress_math_captcha_stylesheet_is_not_a_challenge():
    spec = importlib.util.spec_from_file_location('school_web', Path(__file__).resolve().parents[1].joinpath('tools', 'school_web.py'))
    W = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(W)
    assert not W.CHALLENGE.search("<link rel='stylesheet' id='math-captcha-frontend-css' href='/wp-content/plugins/wp-math-captcha/css/frontend.css'>")
    assert W.CHALLENGE.search('<div class="h-captcha" data-sitekey="x"></div>')


# Cut from the stored rendered DOM of cs.fudan.edu.cn/zzjs_39692/list.htm (js_render, 20261210T040737).
RENDERED = '<div class="letter let1 A"><div class="let_Tt"><span>A</span></div><ul class="let_con clearfix"><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/ahr/list.htm" target="_blank" title="敖海荣">敖海荣</a></span></li><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/ahl/list.htm" target="_blank" title="安海龙">安海龙</a></span></li></ul></div><div class="letter let1 B"><div class="let_Tt"><span>B</span></div><ul class="let_con clearfix"><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/bg/list.htm" target="_blank" title="薄格">薄格</a></span></li></ul></div><div class="letter let1 post6"><div class="let_Tt"><span>青年研究员</span></div><ul class="let_con clearfix"><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/xy1/list.htm" target="_blank" title="许扬">许扬</a></span></li><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/dhh/list.htm" target="_blank" title="丁恒辉">丁恒辉</a></span></li><li class="news n1 clearfix"> <span class="news_title"><a href="http://ai.fudan.edu.cn/hc/list.htm" target="_blank" title="黄橙">黄橙</a></span></li></ul></div><div class="letter let1 post8" style="display: none;"><div class="let_Tt"><span>高级讲师</span></div><ul class="let_con clearfix"></ul></div>'


def test_rendered_ranked_blocks_take_the_page_rank_as_title():
    rows = F.fudan_cs_rendered_ranked(RENDERED)
    by = {r['name_listed']: r for r in rows}
    assert len(rows) == len(by) >= 3
    ranked = [r for r in rows if r['titles']]
    assert ranked and all(r['titles'][0] == '青年研究员' for r in ranked)
    assert any(not r['titles'] for r in rows)
    assert F.parse(RENDERED)[0] == 'fudan_cs_rendered_ranked'


# Cut from the stored archived copy (20250831224915) of cs.fudan.edu.cn/_wp3services/generalQuery?queryObj=teacherHome.
FEED = '{"total":287,"data":[{"columnId":37039,"siteId":577,"title":"曹袖","career":"","exField1":"高级工程师","exField6":"教授级高级工程师","exField7":"","cnUrl":"http://cs.fudan.edu.cn/cx/list.htm"},{"columnId":37042,"siteId":577,"title":"曹瑜","career":"","exField1":"助理研究员","exField6":"无","exField7":"","cnUrl":"http://cs.fudan.edu.cn/cy_37042/list.htm"},{"columnId":37045,"siteId":577,"title":"柴洪峰","career":"","exField1":"教授","exField6":"教授","exField7":"","cnUrl":"http://cs.fudan.edu.cn/chf/list.htm"},{"columnId":1,"siteId":577,"title":"薄格","career":"","exField1":"","exField6":"无","exField7":"","cnUrl":"http://cs.fudan.edu.cn/bg/list.htm"}]}'


def test_wp3_teacherhome_feed_2025():
    rows = F.fudan_cs_wp3_teacherhome(FEED)
    assert [r['name_listed'] for r in rows] == ['曹袖', '曹瑜', '柴洪峰', '薄格']
    assert all(r['titles'] == [] for r in rows)
    assert rows[0]['profile'].endswith('/cx/list.htm') and 'mailto' not in str(rows)
    assert F.fudan_cs_wp3_teacherhome('<html></html>') == []
    assert F.FORMATS['fudan_cs_wp3_teacherhome'][1].search(FEED)


# The retained 2026 roster prints two 张凯 entries with different profile URLs.
def test_rendered_same_name_profiles_keep_their_own_rank():
    page = '<div class="letter"><div class="let_Tt">Z</div><span class="news_title"><a href="/zk/list.htm" title="张凯">张凯</a></span><span class="news_title"><a href="/zk1/list.htm" title="张凯">张凯</a></span></div><div class="letter"><div class="let_Tt">教授</div><span class="news_title"><a href="/zk/list.htm" title="张凯">张凯</a></span></div>'
    rows = F.fudan_cs_rendered_ranked(page)
    assert len(rows) == 2
    by_profile = {r['profile']: r for r in rows}
    assert by_profile['/zk/list.htm']['titles'] == ['教授']
    assert by_profile['/zk/list.htm']['quote_parts'] == ['张凯', '教授']
    assert by_profile['/zk1/list.htm']['titles'] == []
    assert 'quote_parts' not in by_profile['/zk1/list.htm']


def test_rendered_ranked_and_alphabetical_repeat_is_one_source_entry():
    page = '<div class="letter"><div class="let_Tt">A</div><span class="news_title"><a href="/a/list.htm" title="敖海荣">敖海荣</a></span></div><div class="letter"><div class="let_Tt">副教授</div><span class="news_title"><a href="/a/list.htm" title="敖海荣">敖海荣</a></span></div>'
    rows = F.fudan_cs_rendered_ranked(page)
    assert len(rows) == 1
    assert rows[0]['titles'] == ['副教授']
    assert rows[0]['profile'] == '/a/list.htm'

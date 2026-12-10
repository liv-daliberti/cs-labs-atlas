"""Renmin University listing formats: fixtures are cut from real stored Wayback captures (info.ruc.edu.cn/academic_faculty.php 20180610 and 20220518,
info.ruc.edu.cn/jsky/szdw/ajxjgcx/bx/bx1/index.htm 20251026, ai.ruc.edu.cn/academicfaculty/index.htm 20200809, gsai.ruc.edu.cn/addons/teacher/index/index.html
20240708), trimmed to two cards each, photos and biographies emptied. No contact lines are kept."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('listing_formats', Path(__file__).resolve().parents[1].joinpath('tools', 'listing_formats.py'))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

CARD_2018 = '<div class="check_box2"><div class="choices"><div class="text ">不限</div><div class="text click">教授</div></div></div><div class="card">\n\t\t\t\t\t\t\t<div class="photo"></div><div class="name"><a href="academic_professor.php?teacher_id=56"  target="_blank">陈红（教授）</a></div><div class="research"><p><b>研究方向</b></p><p>大数据管理与隐私保护、基于新硬件的数据管理与数据分析、数据仓库与数据挖...</p></div>\n\t\t\t\t\t\t<div class="courses"><p><b>讲授课程</b></p><p></p></div>\n\t\t\t\t\t\t</div><div class="card">\n\t\t\t\t\t\t\t<div class="photo"></div><div class="name"><a href="academic_professor.php?teacher_id=57"  target="_blank">杜小勇（教授）</a></div><div class="research"><p><b>研究方向</b></p><p>数据管理技术、语义网技术、智能信息检索技术；</p></div>\n\t\t\t\t\t\t<div class="courses"><p><b>讲授课程</b></p><p></p></div>\n\t\t\t\t\t\t</div>'

RESEARCH_2022 = '<div class = "research">\n\t \t\t\t\t\t\t\t\t\t<a href="academic_professor.php?teacher_id=42">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t<div class = "research-text">\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text1">柴云鹏（教授）</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text2">研究方向</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text3">云计算资源管理、分布式大数据系统、新硬件系统优化等</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text2">讲授课程</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text3">《计算机系统基础I》、《计算机系统基础II》、《新生研讨课》</div>\n\t\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t\t</a>\n\t\t\t\t\t\t\t\t\t</div><div class = "research">\n\t \t\t\t\t\t\t\t\t\t<a href="academic_professor.php?teacher_id=56">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t<div class = "research-text">\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text1">陈红（教授）</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text2">研究方向</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text3">大数据管理与隐私保护，基于新硬件的数据管理与数据分析，机器学习、...</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text2">讲授课程</div>\n\t\t\t\t\t\t\t\t\t\t\t\t<div class = "text3">数据库系统概论荣誉课程、数据库系统概论、数据库系统实现</div>\n\t\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t\t</a>\n\t\t\t\t\t\t\t\t\t</div>'

CMS_2025 = '<div class="query-mode-box check_box2"><div class="query-mode set-margin1 text active"><a href="../js/index.htm">教授</a></div></div><div class="research">\n\t\t\t\t\t\t\t\t<a href="../../jsjkxyjsx1/fjs2/5ae94aeb9bda4b279e9baae7260066f4.htm">\n\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t<div class="research-text">\n\t\t\t\t\t\t\t\t\t\t<div class="text1">卞昊穹</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text2">研究方向</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text3">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t云原生数据库/数据仓库/数据湖，面向AI的新型存储系统，新硬件数据系统\n\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text2">讲授课程</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text3">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t计算机系统基础II (ICS2) 、实用数据库开发、开源软件...\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t</a>\n\t\t\t\t\t\t\t</div><div class="research">\n\t\t\t\t\t\t\t\t<a href="../../xxjsjcjys1/fjs3/8a88810f50d54489a132689aa6e60e0c.htm">\n\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t<div class="research-text">\n\t\t\t\t\t\t\t\t\t\t<div class="text1">曹巍</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text2">研究方向</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text3">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t数据库管理系统，数据库自调优自管理\n\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text2">讲授课程</div>\n\t\t\t\t\t\t\t\t\t\t<div class="text3">\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t\t\t</a>\n\t\t\t\t\t\t\t</div>'

AI_OLD = '<ul class="teacher_list"><li>\n\t\t\t\t\t\t<a href="20190813020.html">\n\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t<div class="info">\n\t\t\t\t\t\t\t\t<h5>潘云鹤<span>院士</span></h5>\n\t\t\t\t\t\t\t\t<p></p>\n\t\t\t\t\t\t\t\t<span style="font-size: 14px;\n    font-weight: bold;\n    color: #d80413;">查看更多</span>\n\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t</a>\n\t\t\t\t\t</li><li>\n\t\t\t\t\t\t<a href="20190813021.html">\n\t\t\t\t\t\t\t\n\t\t\t\t\t\t\t<div class="info">\n\t\t\t\t\t\t\t\t<h5>文继荣<span>教授（拟聘长聘教授）</span></h5>\n\t\t\t\t\t\t\t\t<p></p>\n\t\t\t\t\t\t\t\t<span style="font-size: 14px;\n    font-weight: bold;\n    color: #d80413;">查看更多</span>\n\t\t\t\t\t\t\t</div>\n\t\t\t\t\t\t</a>\n\t\t\t\t\t</li></ul>'

GSAI = '<div class="tutor media  p-all-20 ">\n            <div class="author-img m-r-20" style="background-image: url(/uploads/20210909/e77959b4a8f5abf57de478466322643a.png) "></div>\n            <div class="media-body">\n                <h2><a href="https://gsai.ruc.edu.cn/ai">潘云鹤</a><small class="fs-16 m-l-10">高瓴人工智能学院首任学术委员会主任</small></h2>\n                <p class="position"></p>\n               \n                <div class=" m-t-10 link">\n\t\t\t\t<a href="https://gsai.ruc.edu.cn/ai" class="btn btn-default btn-sm">中文</a>\n\t\t\t\t\n                   <a href="https://gsai.ruc.edu.cn/english/ai" class="btn btn-default btn-sm">EN</a>\n                </div>\n                \n            </div>\n        </div><div class="tutor media  p-all-20 ">\n            <div class="author-img m-r-20" style="background-image: url(/uploads/20220816/db677a3db86c89d10a58eeab2ebb0c23.jpg) "></div>\n            <div class="media-body">\n                <h2><a href="https://gsai.ruc.edu.cn/jrwen">文继荣</a><small class="fs-16 m-l-10">教授（长聘教授）</small></h2>\n                <p class="position"></p>\n               \n                <div class=" m-t-10 link">\n\t\t\t\t<a href="https://gsai.ruc.edu.cn/jrwen" class="btn btn-default btn-sm">中文</a>\n\t\t\t\t\n                   <a href="https://gsai.ruc.edu.cn/english/jrwen" class="btn btn-default btn-sm">EN</a>\n                </div>\n                \n            </div>\n        </div>'


def test_info_php_cards_2018():
    name, rows = F.parse(CARD_2018)
    assert name == 'renmin_info_faculty'
    assert [r['name_listed'] for r in rows] == ['陈红', '杜小勇']
    assert rows[0]['titles'] == ['教授'] and rows[0]['quote_parts'] == ['陈红（教授）']
    assert not F.is_paged(CARD_2018)


def test_info_php_research_cards_2022():
    name, rows = F.parse(RESEARCH_2022)
    assert name == 'renmin_info_faculty'
    assert [(r['name_listed'], r['titles']) for r in rows] == [('柴云鹏', ['教授']), ('陈红', ['教授'])]


def test_info_cms_cards_take_the_active_rank_tab():
    name, rows = F.parse(CMS_2025)
    assert name == 'renmin_info_faculty'
    assert [r['name_listed'] for r in rows] == ['卞昊穹', '曹巍']
    assert all(r['titles'] == ['教授'] for r in rows)


def test_info_cms_unfiltered_page_has_no_title():
    html = CMS_2025.replace('set-margin1 text active', 'set-margin1 text').replace('教授</a>', '不限</a>', 1)
    _, rows = F.parse(html, 'renmin_info_faculty')
    assert rows and all(r['titles'] == [] for r in rows)


def test_ai_old_teacher_list():
    name, rows = F.parse(AI_OLD)
    assert name == 'renmin_ai_faculty'
    assert [r['name_listed'] for r in rows] == ['潘云鹤', '文继荣']
    assert rows[1]['titles'] == ['教授（拟聘长聘教授）']


def test_gsai_tutor_cards():
    name, rows = F.parse(GSAI)
    assert name == 'renmin_ai_faculty'
    assert [r['name_listed'] for r in rows] == ['潘云鹤', '文继荣']
    assert rows[0]['titles'] == ['高瓴人工智能学院首任学术委员会主任']
    assert all('@' not in ' '.join(r['quote_parts']) for r in rows)

"""NJU's current English roster uses plural categories and one category article."""
from pathlib import Path

import pytest

import listing_formats as LF
import listing_rows as LR
import school_config as S


def test_english_roster_category_article_is_not_a_person():
    html = '''<title>Associate Professors</title>
    <li class="col_title"><h2>Associate Professors</h2></li>
    <span class="Article_Title"><a href="/cs_en/person/page.htm" title="Jingcheng Liu">Jingcheng Liu</a></span>
    <span class="Article_Title"><a href="/cs_en/aggregate/page.htm" title="associate professors">associate professors</a></span>'''
    rows = LF.nju_webplus_lists(html)
    assert [(r['name_listed'], r['titles']) for r in rows] == [
        ('Jingcheng Liu', ['Associate Professors']),
    ]
    assert rows[0]['profile'] == '/cs_en/person/page.htm'
    assert LR.quote_of('Associate Professors Jingcheng Liu associate professors', rows[0]) == 'Jingcheng Liu [...] Associate Professors'


@pytest.mark.parametrize(('title', 'rank'), [
    ('Professors', 'ladder'),
    ('Associate Professors', 'ladder'),
    ('Retired Personnel', 'other'),
    ('Lecturers', 'other'),
    ('讲师（专职科研）', 'lecturer'),
    ('助理研究员', 'research'),
    ('教授', 'ladder'),
])
def test_nju_source_category_rank(title, rank, monkeypatch):
    monkeypatch.setattr(S, 'DIR', Path(__file__).resolve().parents[1] / 'schools')
    monkeypatch.setattr(S, '_cache', {})
    assert LR.rank_of([title], S.get('nju')['census']['rank_words']) == rank

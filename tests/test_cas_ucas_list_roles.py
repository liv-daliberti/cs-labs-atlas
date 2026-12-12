import listing_formats as F
import listing_rows as R


def page(category, path='associate-professors'):
    return f'''<ul class="b-pagepath breadcrumb"><li class="active">{category}</li></ul>
    <div class="b-pagecontent"><ul class="b-list"><li><span class="m-date">2015-10-18</span>
    <a href="/index.php/zh-CN/people/{path}/2293-example">EXAMPLE Ada</a></li></ul></div>'''


def test_own_list_category_supplies_role_but_article_date_does_not_become_an_appointment():
    for category, path, title in [('Associate Professors', 'associate-professors', 'Associate Professor'),
                                  ('Lecturers', 'lecturers', 'Lecturer')]:
        html = page(category, path)
        row, = F.cas_ucas_joomla(html)
        assert row['name_listed'] == 'EXAMPLE Ada'
        assert row['titles'] == [title]
        assert row['quote_parts'] == ['EXAMPLE Ada', category]
        assert R.quote_of(f'{category} 2015-10-18 EXAMPLE Ada', row, html)
        assert not any('2015' in str(value) for value in row.values())


def test_navigation_role_or_wrong_category_cannot_label_a_person():
    assert not F.cas_ucas_joomla('<nav>Associate Professors</nav>' + page('Staff'))
    assert not F.cas_ucas_joomla(page('Associate Professors', path='lecturers'))
    assert not F.cas_ucas_joomla(page('Postdocs', path='postdocs'))

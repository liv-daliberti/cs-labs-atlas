import listing_formats as F
import listing_rows as R


def card(name, titles, profile='/faculty/person', body=''):
    return '<div class="people_list_item"><div class="people_list_item_header"><h2 class="people_list_item_name"><a href="'+profile+'"><span class="contact_block_name_link_label">'+name+'</span></a></h2><div class="people_list_item_title_group">'+''.join('<span class="people_list_item_title">'+t+'</span>' for t in titles)+'</div></div><div class="people_list_item_body">'+body+'</div></div>'


def test_roles_belong_to_their_own_directory_card():
    page = '<div class="people_list">'+card('Ada One', ['Associate Professor, Computer Science', 'Computer Science (by Courtesy)'])+card('Ben Two', ['Senior Lecturer, Computer Science'])+'</div>'
    rows = F.uva_engineering_people(page)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Ada One', ['Associate Professor, Computer Science', 'Computer Science (by Courtesy)']), ('Ben Two', ['Senior Lecturer, Computer Science'])]
    assert rows[1]['quote_parts'] == ['Ben Two', 'Senior Lecturer, Computer Science']
    assert rows[0]['profile'] == '/faculty/person'


def test_biography_recruiting_and_unrelated_cards_do_not_supply_rank():
    page = card('Outside', ['Professor'])+'<div class="people_list">'+card('Name Unknown', [], body='Previously Professor at another university. Currently recruiting.')+'</div>'
    rows = F.uva_engineering_people(page)
    assert len(rows) == 1
    assert rows[0]['name_listed'] == 'Name Unknown'
    assert rows[0]['titles'] == []
    assert rows[0]['quote_parts'] == ['Name Unknown']


def test_same_name_different_profiles_and_emeritus_titles_are_preserved():
    page = '<div class="people_list">'+card('Same Name', ['Professor Emeritus, Computer Science'], '/faculty/one')+card('Same Name', ['Lecturer, Computer Science'], '/faculty/two')+'</div>'
    rows = F.uva_engineering_people(page)
    assert len(rows) == 2
    assert [r['profile'] for r in rows] == ['/faculty/one', '/faculty/two']
    assert R.rank_of(rows[0]['titles']) == 'emeritus'
    assert R.rank_of(rows[1]['titles']) == 'lecturer'


def test_invisible_name_mark_does_not_enter_identity():
    rows = F.uva_engineering_people('<div class="people_list">'+card('  Ada One \ufeff ', ['Professor, Computer Science'])+'</div>')
    assert rows[0]['name_listed'] == rows[0]['quote_name'] == 'Ada One'

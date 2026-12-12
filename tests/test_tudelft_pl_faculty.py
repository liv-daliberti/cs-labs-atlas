import listing_formats as F


FACULTY = '<h3>Faculty</h3><ol><li><a href="http://eelcovisser.org">Eelco Visser</a> (Full Professor)</li><li><a href="http://erdweg.org/">Sebastian Erdweg</a> (Assistant Professor)</li><li><a href="http://robbertkrebbers.nl/">Robbert Krebbers</a> (Assistant Professor)</li></ol>'


def test_inline_roles_stay_with_their_own_faculty_names():
    rows = F.tudelft_pl_faculty(FACULTY)
    assert [(r['name_listed'], r['titles']) for r in rows] == [('Eelco Visser', ['Full Professor']), ('Sebastian Erdweg', ['Assistant Professor']), ('Robbert Krebbers', ['Assistant Professor'])]
    assert rows[0]['quote_parts'] == ['Eelco Visser (Full Professor)']
    assert rows[1]['homepage'] == 'http://erdweg.org/'


def test_professor_titles_in_other_sections_do_not_enter_faculty():
    page = FACULTY+'<h3>Visitors</h3><ol><li><a href="/visitor">Other Professor</a> (Full Professor)</li></ol><h3>Postdocs</h3><ol><li><a href="/postdoc">Other Person</a> (Assistant Professor elsewhere)</li></ol>'
    assert len(F.tudelft_pl_faculty(page)) == 3
    assert F.tudelft_pl_faculty('<h3>Faculty</h3><h3>Visitors</h3><ol><li><a href="/visitor">Other Professor</a> (Full Professor)</li></ol>') == []


def test_a_printed_member_without_rank_remains_unknown():
    rows = F.tudelft_pl_faculty('<h3>Faculty</h3><ol><li><a href="/unknown">Unknown Name</a></li></ol>')
    assert rows[0]['name_listed'] == 'Unknown Name'
    assert rows[0]['titles'] == []

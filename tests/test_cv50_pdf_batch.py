import cv50_pdf_batch as B


def test_marker_binds_pi_not_coauthor():
    text = 'A paper\nJoshua B. Tenenbaum 2 Other Person 1\nAbstract\n1 Brown University 2 MIT.\n'
    how, quotes, explicit = B.marker_tie(text, ['Joshua B. Tenenbaum'], 'mit')
    assert how == 'marker' and explicit
    assert any('2 MIT.' in q for q in quotes)
    assert B.marker_tie(text, ['Other Person'], 'mit') == (None, [], True)


def test_section_number_cannot_lend_affiliation():
    text = 'A paper\nJoshua B. Tenenbaum 2\n1 Brown University\n2 Introduction\nOur collaborators at MIT supplied data.'
    assert B.marker_tie(text, ['Joshua B. Tenenbaum'], 'mit') == (None, [], True)


def test_contact_domain_does_not_prove_the_printed_institution():
    text = 'A paper\nJoshua B. Tenenbaum 2\n2 Other University, contact joshua@mit.edu.\n'
    assert B.marker_tie(text, ['Joshua B. Tenenbaum'], 'mit') == (None, [], True)


def test_pi_may_have_a_genuine_joint_affiliation():
    text = 'Title\nJun Zhu1,2,3\n1 Tsinghua University\n2 Pazhou Lab\n3 RealAI\n'
    assert B.marker_tie(text, ['Jun Zhu'], 'tsinghua')[0] == 'marker'


def test_institution_starting_with_the_is_an_affiliation():
    text = 'Title\nBei Yu1\n1 The Chinese University of Hong Kong\n'
    assert B.marker_tie(text, ['Bei Yu'], 'cuhk')[0] == 'marker'


def test_bare_university_name_does_not_override_different_marker():
    text = 'Title\nSergey Levine 2 Other Person 1\n1 UC Berkeley 2 MIT.\n'
    assert B.marker_tie(text, ['Sergey Levine'], 'berkeley') == (None, [], True)


def test_full_multicomponent_given_name_and_reversed_catalogue_form():
    text = 'Title\nXiaohai Tian1,2, Eng Siong Chng2 and Haizhou Li1\n1 National University of Singapore\n2 Nanyang Technological University, Singapore\n'
    assert B.marker_tie(text, ['Chng Eng Siong', 'Eng Siong Chng'], 'ntu')[0] == 'marker'


def test_pdf_url_patterns_use_existing_publisher_layouts():
    assert B.pdf_locations('https://proceedings.mlr.press/v235/luo24h.html')[0] == 'https://raw.githubusercontent.com/mlresearch/v235/main/assets/luo24h/luo24h.pdf'
    assert B.pdf_locations('https://proceedings.mlr.press/v48/balkanski16.html')[0] == 'https://proceedings.mlr.press/v48/balkanski16.pdf'
    assert B.pdf_locations('https://example.edu/poster/paper.pdf') == []
    assert B.pdf_locations('https://example.edu/cv.pdf') == []

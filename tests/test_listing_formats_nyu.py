from listing_formats import parse


def test_nyu_broken_homepage_label_keeps_faculty_without_invented_url():
    html = ('<ul><li><p class="name bold"><a href="Personal website">Magdalena Fuentes</a></p>'
            '<p class="title">Assistant Professor, Faculty Fellow</p></li></ul>')
    rows = parse(html, 'nyu_cs_dynamic')[1]
    assert len(rows) == 1 and rows[0]['name_listed'] == 'Magdalena Fuentes'
    assert rows[0]['titles'] == ['Assistant Professor, Faculty Fellow']
    assert rows[0]['homepage'] is None


def test_nyu_cs_dynamic_keeps_name_title_and_homepage_only():
    html = ('<ul><li class="col-sm-6"><span class="row"><div><p class="name bold"><a href="http://cs.nyu.edu/~khot/">Subhash Khot</a></p>'
            '<p class="title">Silver Professor of Computer Science</p><p class="info">Email: khot at cs.nyu.edu<br/>Office: WWH 416</p></div></span></li>'
            '<li><p class="name bold">Plain Name</p><p class="title">Clinical Assistant Professor of Computer Science</p></li></ul>')
    _, rows = parse(html, 'nyu_cs_dynamic')
    assert rows == [dict(name_listed='Subhash Khot', titles=['Silver Professor of Computer Science'], homepage='http://cs.nyu.edu/~khot/', division=None),
                    dict(name_listed='Plain Name', titles=['Clinical Assistant Professor of Computer Science'], homepage=None, division=None)]
    assert 'Email' not in str(rows)


def test_nyu_cds_2017_keeps_only_cds_faculty_group():
    def card(n, t):
        return f'<li><article class="hentry"><div><a href="http://x.edu/{n[0]}"><h3 class="accent">{n}</h3></a><h6><em>{t}</em></h6><span class="research-interest">topic</span></div></article></li>'
    html = ('<div class="post-list dt_people sc"><h2 class="post-list-title">Staff</h2><ul>' + card('Some Staff', 'Director of Operations') + '</ul></div>'
            '<div class="post-list dt_people sc"><h2 class="post-list-title">CDS Faculty</h2><ul>' + card('Cristina Savin (Starting Fall 2017)', 'Assistant Professor of Neural Science and Data Science') + '</ul></div>'
            '<div class="post-list"><h2 class="post-list-title">Affiliated Faculty</h2><ul>' + card('Other Person', 'Professor of Physics') + '</ul></div>')
    _, rows = parse(html, 'nyu_cds_wp_2017')
    assert [r['name_listed'] for r in rows] == ['Cristina Savin']
    assert rows[0]['titles'] == ['Assistant Professor of Neural Science and Data Science']


def test_nyu_tandon_cards_keeps_faculty_groups_and_both_template_eras():
    def card(n, t, tag):
        name = f'<h3 class="h4"><a href="/faculty/x"><span>{n}</span></a></h3>' if tag == 'h3' else f'<div class="h4"><a href="/faculty/x"><span>{n}</span></a></div>'
        return f'<article class="node node--type-profile"><div class="card-body">{name}<div class="field--name-field-title">{t}</div></div></article>'
    html = ('<h2>Core Faculty</h2>' + card('A Person', 'Professor', 'h3') + card('B Person', 'Industry Assistant Professor', 'div')
            + '<h2>Global Network Faculty</h2>' + card('Shanghai Person', 'Professor', 'h3')
            + '<h2>Emeritus Faculty</h2>' + card('Old Person', 'Professor Emeritus', 'h3') + '<h2>Staff</h2>' + card('Staff Person', 'Program Coordinator', 'h3'))
    rows = parse(html, 'nyu_tandon_cards')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [('A Person', 'Core Faculty'), ('B Person', 'Core Faculty'), ('Old Person', 'Emeritus Faculty')]


def test_nyu_cds_profile_cards_names_titles_and_links():
    html = ('<ul class="sub-cat"><li><a href="/x">Joint</a></li></ul><div class="post-list dt_people sc"><ul><li><div class="profile-card"><article class="hentry">'
            '<a href="https://cims.nyu.edu/~sbowman/"><div class="post-header"><h3 class="accent">Sam Bowman</h3><hr><h6><span style="display: block;">Associate Professor of Linguistics and Data Science</span></h6></div></a></article></div></li></ul></div>')
    assert parse(html, 'nyu_cds_profile_cards')[1] == [dict(name_listed='Sam Bowman', titles=['Associate Professor of Linguistics and Data Science'], homepage='https://cims.nyu.edu/~sbowman/', division=None)]


def test_nyu_cs_dynamic_splits_the_associated_affiliated_section():
    def li(n, t):
        return f'<li><p class="name bold">{n}</p><p class="title">{t}</p></li>'
    html = ('<h1>PhD Advisors</h1><h2>Tenure-Track Faculty</h2><ul>' + li('A TT', 'Professor of Computer Science') + '</ul>'
            '<h2>Associated/Affiliated Faculty</h2><ul>' + li('B Aff', 'Professor of ECE at NYU Tandon') + '</ul>')
    assert [r['name_listed'] for r in parse(html, 'nyu_cs_dynamic')[1]] == ['A TT']
    rows = parse(html, 'nyu_cs_affiliated')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [('B Aff', 'Associated/Affiliated Faculty')]
    # the pre-2026 pages have no h2 sections: everything is the main list, nothing is affiliated
    plain = '<h1>Faculty</h1><ul>' + li('C Old', 'Associate Professor of Computer Science') + '</ul>'
    assert len(parse(plain, 'nyu_cs_dynamic')[1]) == 1 and parse(plain, 'nyu_cs_affiliated')[1] == []


def test_nyu_tandon_main_and_courtesy_groups_do_not_mix():
    def card(n, t):
        return f'<article class="node node--type-profile"><div class="card-body"><h3><a href="/faculty/x">{n}</a></h3><div class="field--name-field-title">{t}</div></div></article>'
    html = ('<h2>Core Faculty</h2>' + card('A Core', 'Professor') + '<h2>Affiliated Faculty</h2>' + card('B Aff', 'Professor')
            + '<h2>Associated Faculty</h2>' + card('C Assoc', 'Associate Professor') + '<h2>Emeritus Faculty</h2>' + card('D Emer', 'Professor Emeritus'))
    assert [r['name_listed'] for r in parse(html, 'nyu_tandon_main')[1]] == ['A Core', 'D Emer']
    assert [r['name_listed'] for r in parse(html, 'nyu_tandon_courtesy')[1]] == ['B Aff', 'C Assoc']


def test_tandon_2018_h4_cards_keep_literal_faculty_groups_and_own_titles():
    def card(name, title):
        return ('<article class="node node--type-profile"><div class="card-body">'
                f'<h4 class="mb-0"><a href="/faculty/person">{name}</a></h4>'
                f'<div class="field--name-field-title">{title}</div>'
                '<p>private@example.edu</p></div></article>')
    html = ('<h2>Faculty</h2>' + card('Boris Aronov', 'Professor')
            + '<h2>Teaching Faculty</h2>' + card('Greg Aloupis', 'Industry Professor')
            + '<h2>Researching Professors</h2>' + card('Nan Cao', 'Research Assistant Professor')
            + '<h2>Presidential Fellows</h2>' + card('David Goodman', 'Professor Emeritus')
            + card('Honorary Fellow', 'Presidential Fellow')
            + '<h2>Affiliates</h2>' + card('Nizar Habash', 'Professor')
            + '<h2>Global Network Faculty</h2>' + card('Other Campus', 'Professor')
            + '<h2>Staff</h2>' + card('Staff Member', 'Department Manager'))
    main = parse(html, 'nyu_tandon_main')[1]
    assert [(r['name_listed'], r['titles'], r['division']) for r in main] == [
        ('Boris Aronov', ['Professor'], 'Faculty'),
        ('Greg Aloupis', ['Industry Professor'], 'Teaching Faculty'),
        ('Nan Cao', ['Research Assistant Professor'], 'Researching Professors'),
        ('David Goodman', ['Professor Emeritus'], 'Presidential Fellows'),
    ]
    courtesy = parse(html, 'nyu_tandon_courtesy')[1]
    assert [(r['name_listed'], r['division']) for r in courtesy] == [('Nizar Habash', 'Affiliates')]
    assert 'private@example.edu' not in str(main + courtesy)

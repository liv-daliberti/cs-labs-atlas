from bs4 import BeautifulSoup
from listing_formats import parse
from listing_rows import quote_of, rank_of

# TUM charter rank words (schools/tum.toml [census].rank_words), the part these tests need
RW = {
    'emeritus': r'\bemerit(?:us|a|i)\b|\bretired\s+professor|\bim\s+ruhestand|\bemeriti\s+of\s+excellence',
    'adjunct': r'\badjunct\b|\bhonorary\s+professor|\bhonorarprofessor|\baffiliated\s+professor|\bdistinguished\s+affiliated\b|\bzweitmitglied|\bau(?:ß|ss)erplanm',
    'research': r'\bprivatdozent|\bPD\s+Dr\b|\bjunior\s+fellow|\bnachwuchsgruppenleiter',
    'ladder': r'\bprof\b\.?|\bordinari(?:us|a)\b|\bextraordinari(?:us|a)\b|\blehrstuhl\b|\bfull\s+professor\b',
}

LEGACY_2016 = (
    '<div id="c2421" class="csc-default"><h1>Professorinnen &amp; Professoren</h1></div>'
    '<dl class="csc-textpic-image"><dt></dt><dd class="csc-textpic-caption"><p><a href="http://wwwalbers.in.tum.de/personen/albers/index.html.de" class="external-link"><span>&nbsp;</span>Prof. S. Albers </a></p>'
    '<p><a href="http://wwwalbers.in.tum.de/index.html.de"><span>&nbsp;</span>Lehrstuhl XIV</a></p>&nbsp;&nbsp;Ordinaria</dd></dl>'
    '<dl class="csc-textpic-image"><dt></dt><dd class="csc-textpic-caption"><p><a href="http://x/">Prof. A. Bode </a></p><p><a href="http://y/">Lehrstuhl X</a></p>&nbsp;&nbsp;Honorarprofessor</dd></dl>'
    '<div id="c3273" class="csc-default"><h1>Nachwuchsgruppenleiterinnen &amp; Nachwuchsgruppenleiter</h1></div>'
    '<dl class="csc-textpic-image"><dt></dt><dd class="csc-textpic-caption"><p><a href="http://h/">Dr. Matthias Heinig</a></p><p><a href="http://z/">Lehrstuhl XII</a></p></dd></dl>'
)


def test_legacy_2016_captions_initial_names_and_groups():
    rows = parse(LEGACY_2016, 'tum_infk_caption_2016')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [
        ('S. Albers', 'Professorinnen & Professoren'), ('A. Bode', 'Professorinnen & Professoren'),
        ('Matthias Heinig', 'Nachwuchsgruppenleiterinnen & Nachwuchsgruppenleiter')]
    assert rows[0]['titles'] == ['Prof.', 'Lehrstuhl XIV', 'Ordinaria'] and rows[0]['homepage'].endswith('albers/index.html.de')
    assert [rank_of(r['titles'], RW) for r in rows] == ['ladder', 'adjunct', 'research']


def test_legacy_2016_quote_is_verbatim_in_the_page_text():
    flat = 'Prof. S. Albers Lehrstuhl XIV Ordinaria Prof. A. Bode Lehrstuhl X Honorarprofessor Nachwuchsgruppenleiterinnen & Nachwuchsgruppenleiter Dr. Matthias Heinig Lehrstuhl XII'
    rows = parse(LEGACY_2016, 'tum_infk_caption_2016')[1]
    assert quote_of(flat, rows[0]) == 'Prof. S. Albers Lehrstuhl XIV Ordinaria'
    assert quote_of(flat, rows[2]).endswith('Nachwuchsgruppenleiterinnen & Nachwuchsgruppenleiter')


PEOPLE_2018 = (
    '<div id="c3060"><h1 class="hx">Professors</h1></div>'
    '<div id="c3067"><h2 class="hx lines">Prof. Dr. Susanne Albers</h2><div class="csc-textpic"><div class="csc-textpic-text void"><p> Full Professor - Chair 14\n</p>'
    '<p><a href="http://wwwalbers.in.tum.de/index.html.en">Theoretical Computer Science<br /></a></p>'
    '<p><a href="http://wwwalbers.in.tum.de/personen/albers/index.html.en">Professor\'s Profile</a></p></div></div></div>'
    '<div id="c3274"><h2 class="hx large">TUM Junior Fellows</h2></div>'
    '<div id="c3275"><h2 class="hx lines">Dr. Matthias Heinig</h2><div class="csc-textpic-text void"><p><a href="https://www.bioinformatics.in.tum.de/"> Bioinformatics</a></p>'
    '<p><a href="https://www.helmholtz-muenchen.de/x/index.html">Profile</a></p></div></div>'
    '<div id="c3278"><h2 class="hx large">Adjunct Teaching Professor</h2></div>'
    '<div id="c3279"><h2 class="hx lines">PD Dr. rer. nat. Georg Groh</h2><div class="csc-textpic-text void"><p><a href="http://www.social.in.tum.de">Chair 11</a> - Research Group Social Computing</p>'
    '<p><a href="https://www.social.in.tum.de/team/georggroh/">Profile</a></p></div></div>'
)


def test_people_2018_h2_cards_groups_and_ranks():
    rows = parse(PEOPLE_2018, 'tum_infk_people_2018')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [
        ('Susanne Albers', 'Professors'), ('Matthias Heinig', 'TUM Junior Fellows'), ('Georg Groh', 'Adjunct Teaching Professor')]
    assert rows[0]['titles'] == ['Prof. Dr.', 'Full Professor - Chair 14']
    assert rows[0]['homepage'] == 'http://wwwalbers.in.tum.de/personen/albers/index.html.en'
    assert [rank_of(r['titles'], RW) for r in rows] == ['ladder', 'research', 'adjunct']


def test_people_2018_german_era_rank_paragraph_and_acting_chairs():
    html = ('<h1 class="hx">Professorinnen und Professoren</h1>'
            '<div class="frame" id="c1"><h2 class="hx lines">Prof. Dr. rer. nat. habil. Michael Luttenberger</h2><p></p><p><a href="/in/tum-campus-heilbronn/informatics-heilbronn-1/">Efficient Algorithms</a></p><p>Zum Professorenprofil</p></div>'
            '<div class="frame" id="c2"><h2 class="hx lines">Prof. Dr.-Ing. Carsten Trinitis</h2><p>Vertretung der Professur Rechnerarchitektur und Betriebssysteme, TUM Standort Heilbronn</p><p><a href="https://www.in.tum.de/caps/">Computer Architecture</a></p></div>')
    rows = parse(html, 'tum_infk_people_2018')[1]
    assert [r['name_listed'] for r in rows] == ['Michael Luttenberger', 'Carsten Trinitis']
    assert rows[0]['titles'] == ['Prof. Dr. rer. nat. habil.', 'Efficient Algorithms']
    assert rows[1]['titles'][1].startswith('Vertretung der Professur')
    assert all(quote_of('x Prof. Dr.-Ing. Carsten Trinitis Vertretung der Professur Rechnerarchitektur und Betriebssysteme, TUM Standort Heilbronn y', r) for r in rows[1:])


CIT = (
    '<main><h1>Professors</h1><div class="c-tummemberlist c-tummemberlist--gallery"><h2 class="first">Professors</h2><div class="c-tummemberlist__gallery">'
    '<div class="c-tummemberlist__gallery-item"><div class="c-tummemberlist__name"><a href="https://campus.tum.de/x" target="_blank"><span class="title">Prof. Dr.sc. ETH Zürich</span> Reto Achermann</a></div></div>'
    '<div class="c-tummemberlist__gallery-item"><div class="c-tummemberlist__name"><a href="https://campus.tum.de/y"><span class="title">Prof.</span> Chunyang Chen</a></div></div></div></div>'
    '<div class="frame"><h2>Affiliated Professors</h2></div><div class="frame frame-type-textmedia"><ul><li><a href="https://www.professoren.tum.de/en/bannert-maria">Maria Bannert</a></li></ul></div>'
    '<div class="frame"><h2>TUM Distinguished Affiliated Professors</h2></div><div class="frame frame-type-textmedia"><ul><li>Eveline Gottzein (1931-2023)</li></ul></div>'
    '<div class="frame"><h2>News from School</h2></div><div class="frame frame-type-textmedia"><ul><li>Some news item title here</li></ul></div></main>'
)


def test_cit_memberlist_gallery_and_plain_lists():
    rows = parse(CIT, 'tum_cit_memberlist')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [
        ('Reto Achermann', 'Professors'), ('Chunyang Chen', 'Professors'), ('Maria Bannert', 'Affiliated Professors'),
        ('Eveline Gottzein', 'TUM Distinguished Affiliated Professors')]
    assert rows[0]['titles'] == ['Prof. Dr.sc. ETH Zürich', 'Professors']
    assert rows[2]['profile'].endswith('bannert-maria')
    assert [rank_of(r['titles'], RW) for r in rows] == ['ladder', 'ladder', 'adjunct', 'adjunct']
    flat = 'Professors Prof. Dr.sc. ETH Zürich Reto Achermann Prof. Chunyang Chen Affiliated Professors Maria Bannert'
    assert quote_of(flat, rows[0]) == 'Prof. Dr.sc. ETH Zürich Reto Achermann [...] Professors'


def test_cit_german_headings_rank_words():
    assert rank_of(['Prof. Dr.', 'Professorinnen und Professoren im Ruhestand'], RW) == 'emeritus'
    assert rank_of(['Zweitmitglieder'], RW) == 'adjunct'
    assert rank_of(['Honorarprofessorinnen und Honorarprofessoren'], RW) == 'adjunct'


FIGURES = (
    '<figure class="image"><img src="/a.jpg" alt="" /><figcaption class="image-caption">Prof. F.L. Bauer ♱<br />\nOrdinarius<br />\n1962 - 1989</figcaption></figure>'
    '<figure class="image"><a href="https://www.in.tum.de/caps/mitarbeiter/bode/"><img src="/b.jpg" alt="" /></a>'
    '<figcaption class="image-caption">Prof. A. Bode<br />\nOrdinarius<br />\n1987 - 2012</figcaption></figure>'
)


def test_figure_captions_emeriti_gallery():
    rows = parse(FIGURES, 'tum_infk_figure_captions')[1]
    assert [r['name_listed'] for r in rows] == ['F.L. Bauer', 'A. Bode']
    assert rows[1]['homepage'].endswith('/bode/')
    flat = ' '.join(BeautifulSoup(FIGURES, 'html.parser').get_text(' ', strip=True).split())
    assert quote_of(flat, rows[0]) == 'Prof. F.L. Bauer ♱ Ordinarius 1962 - 1989'
    assert rank_of(rows[0]['titles'], RW) == 'ladder'


CIT_2022 = (
    '<div class="tummemberlist gallery"><h2 class="first" id="ml648p1">Professor*innen</h2><ul class="group"><li>'
    '<div class="name"><a href="https://campus.tum.de/x" target="_blank"><span class="title">Prof. Dr. rer. nat.</span><br />\n Susanne Albers\n</a></div></li>'
    '<li><div class="name"><a href="https://campus.tum.de/y"><span class="title">Prof. Dr.</span><br /> Zeynep Akata-Schulz</a></div></li></ul></div>'
)


def test_cit_2022_template_div_name():
    rows = parse(CIT_2022, 'tum_cit_memberlist')[1]
    assert [r['name_listed'] for r in rows] == ['Susanne Albers', 'Zeynep Akata-Schulz']
    assert rank_of(rows[0]['titles'], RW) == 'ladder'


def test_slot_wide_readers_pick_the_era():
    assert len(parse(LEGACY_2016, 'tum_infk_professors_any')[1]) == 3
    assert len(parse(PEOPLE_2018, 'tum_infk_professors_any')[1]) == 3
    assert len(parse(LEGACY_2016, 'tum_infk_emeriti_any')[1]) == 3
    assert len(parse(FIGURES, 'tum_infk_emeriti_any')[1]) == 2


MATH = (
    '<h1 class="c-page__headline">Professors</h1><div class="c-card-gallery"><div class="c-media c-card"><figure><a href="https://x.ma.tum.de/a/"><img alt="" /></a></figure>'
    '<div class="c-card__body c-media__txt"><p><strong>Prof. Dr. Ulrich Bauer</strong></p><p>Applied Topology&nbsp;and Geometry</p><p><a href="x">ulrich.bauer (at) tum.de</a></p><p><a href="y">Secretariat</a></p></div></div></div>'
    '<h2>Retired professors</h2><div class="c-media c-card"><div class="c-card__body"><p><strong>Prof. Dr. Peter Gritzmann</strong></p><p>Discrete Mathematics</p></div></div>'
)


def test_math_cards_groups_and_quotes():
    rows = parse(MATH, 'tum_math_cards')[1]
    assert [(r['name_listed'], r['division']) for r in rows] == [('Ulrich Bauer', 'Professors'), ('Peter Gritzmann', 'Retired professors')]
    assert rows[0]['homepage'].endswith('/a/') and rows[0]['quote'] == 'Prof. Dr. Ulrich Bauer Applied Topology and Geometry'
    assert rank_of(rows[0]['titles'], RW) == 'ladder' and rank_of(rows[1]['titles'], RW) in ('ladder', 'emeritus')

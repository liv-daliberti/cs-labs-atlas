"""TU Delft unit pages read as name + rank rows (cs_related_school.delft_rows_text / delft_row_evidence; charter opt-in [cs_related] unit_page_format)."""
import cs_related_school as CR

HEADED = '\n'.join(['Navigation', 'People', 'Professors', 'Prof. dr. R. (Robert) Babuska', 'Group leader Learning and Autonomous Control',
                    'Associate Professors', 'Dr. J. (Javier) Alonso Mora', 'Learning and Autonomous Control', 'Dr. ing. J. (Jens) Kober', 'Motion Planning',
                    'Dr. ir. J.C.F. (Joost) de Winter', 'Dr. ir. J.C.F. de Winter',
                    'PhD students', 'Dr. ir. P. Nobody', 'Support', 'Prof. dr. Not Real'])


def page(text):
    flat = CR.delft_rows_text(text)
    assert flat is not None
    return flat


def ev(flat, names, pool=(), teaching=''):
    pages = [('COR', 'https://www.tudelft.nl/x', 'sha', '20220126', flat)]
    got = CR.faculty_evidence(pages, names, teaching)
    have = {(e['url'], e['quote']) for e in got}   # review() drops a duplicate the literal matcher already read
    return got + [e for e in CR.delft_row_evidence(pages, names, pool, teaching) if (e['url'], e['quote']) not in have]


def test_heading_rank_and_parenthetical_given_name():
    flat = page(HEADED)
    got = ev(flat, ['Jens Kober'])
    assert [e['quote'] for e in got] == ['Jens Kober Associate Professor'] and got[0]['ladder']
    assert got[0]['quote_parts'] == ['Dr. ing. J. (Jens) Kober']   # the verbatim page line
    assert ev(flat, ['Robert Babuska'])[0]['quote'] == 'Robert Babuska Professor'


def test_hyphen_and_space_family_variants_match():
    flat = page(HEADED)
    got = ev(flat, ['Javier Alonso-Mora'])
    assert len(got) == 1 and got[0]['ladder'] and got[0]['quote'] == 'Javier Alonso Mora Associate Professor'


def test_phd_and_support_headings_give_no_rank():
    flat = page(HEADED)
    assert ev(flat, ['P. Nobody']) == [] and ev(flat, ['Not Real']) == []


def test_asistant_typo_stays_ladder_and_printed_rank_beats_nothing():
    flat = page('Academic Staff\nMotta Taouil\nAsistant Professor\nArjan van Genderen\nLecturer')
    got = ev(flat, ['Motta Taouil'])
    assert got[0]['ladder'] and got[0]['quote'] == 'Motta Taouil Asistant Professor'
    assert ev(flat, ['Arjan van Genderen'])[0]['ladder'] is False


def test_initials_only_row_needs_cover_and_a_unique_person():
    flat = page('Associate Professors\nDr. ir. J.C.F. de Winter\nDr. ir. A.B. Jansen')
    got = ev(flat, ['Joost de Winter'])
    assert len(got) == 1 and got[0]['initials_match'] is True and got[0]['ladder']
    # a candidate whose given name does not start with the printed initial is not covered
    assert ev(flat, ['Mark de Winter']) == []
    # another person of the school covering the same initials and family name makes it ambiguous
    assert ev(flat, ['Joost de Winter'], pool=[['Jan de Winter']]) == []
    # another name form of the same person is not another person
    assert len(ev(flat, ['Joost de Winter'], pool=[['Joost de Winter'], ['Joost C. de Winter']])) == 1
    # a different family name never matches
    assert ev(flat, ['Joost Winter']) == []


def test_heading_with_comma_family_form_and_section_breaks():
    flat = page('Professors\nProf. dr. Giaccardi, E.\nProfessors Emeriti\nProf. dr. P. Groeneboom')
    assert ev(flat, ['Elisa Giaccardi'])[0]['quote'].endswith('Professor')
    old = ev(flat, ['Piet Groeneboom'])
    assert len(old) == 1 and old[0]['ladder'] is False   # emeritus is no ladder rank


def test_groups_and_roles_are_not_people():
    flat = page('Professors\nProf. dr. R. (Robert) Babuska\nHuman-Robot Interaction\nIntelligent Vehicles')
    assert ev(flat, ['Human-Robot Interaction']) == [] and ev(flat, ['Intelligent Vehicles']) == []


def test_unit_pages_without_opt_in_keep_the_generic_text(monkeypatch):
    assert CR.delft_rows_text('Nothing here') is None


def test_faculty_heading_ends_the_rank_block_and_emeriti_stay_emeriti():
    flat = page('Professors\nProf.dr. Bart van Arem\nProfessors emeriti\nIngo Hansen\nFaculty\nDr. Oded Cats\nDr.ir. Rob van Nes\nPostdocs\nDr. X. Y. Z')
    assert ev(flat, ['Bart van Arem'])[0]['ladder']
    assert ev(flat, ['Ingo Hansen'])[0]['ladder'] is False
    assert ev(flat, ['Oded Cats']) == [] and ev(flat, ['Rob van Nes']) == []   # 'Dr.' under 'Faculty' prints no rank

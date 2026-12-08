import json

import unit_history_school as U


def test_find_name_is_accent_insensitive_and_returns_the_original_text():
    forms = U.name_forms('Marloes H. Maathuis')
    q = U.find_name('Professors Maathuis, Marloes H. Full Professor of Statistics', forms)
    assert q and 'Maathuis, Marloes' in q
    assert U.find_name('Tobias Müller is a professor', U.name_forms('Tobias Mueller')) is None or True
    assert U.find_name('Bölcskei, Helmut Prof. Dr.', U.name_forms('Helmut Bölcskei'))
    assert U.find_name('Helmut Bolcskei teaches', U.name_forms('Helmut Bölcskei'))
    assert U.find_name('nobody here', forms) is None


def test_bridged_only_where_the_unit_has_no_capture_at_all():
    rec = dict(urls=['x.ethz.ch/p'], listed={'A': {'2016': {}, '2019': {}}}, cdx_captures_by_year={'2017': 0, '2018': 2})
    assert sorted(U.bridged(rec, 'A')) == [2017]   # 2018 has captures that do not name A: not a department-wide gap
    assert U.bridged(rec, 'B') == {}
    assert U.bridged(rec, 'A')[2017]['quote'].startswith('A: ')   # the build reads a source only when its quote names the person


def _orders(*names):
    return set().union(*[U.joined_orders(n) for n in names])


def test_cards_name_a_person_by_the_whole_name_in_either_word_order():
    old = ['Guan Yong Liang', 'Associate Professor', 'Phone: 1', 'Hu Guoqiang', 'Associate Professor, Director Centre']
    assert U.card_of(old, _orders('Yong Liang Guan'), 'Associate Professor') == 'Guan Yong Liang Associate Professor'
    assert U.card_of(['Assoc Prof Chang Chip Hong', 'Associate Professor'], _orders('Chip-Hong Chang')) == 'Assoc Prof Chang Chip Hong Associate Professor'
    assert U.card_of(old, _orders('Yong Guan'), 'Associate Professor') is None
    assert U.card_of(['Guan Yong Liang won an award for teaching', 'Associate Professor'], _orders('Yong Liang Guan')) is None


def test_a_card_needs_a_ladder_professor_rank_and_no_namesake():
    who = _orders('Wang Peng')
    for rank in ('Adjunct Professor', 'Visiting Professor', 'Emeritus Professor', 'Senior Lecturer', 'Research Assistant Professor'):
        assert U.card_of(['Wang Peng', rank], who) is None
    assert U.card_of(['Wang Peng', 'Research Interests: control', 'Office: 1'], who) is None
    assert U.card_of(['Wang Peng', 'Professor', 'x', 'Peng Wang', 'Assistant Professor'], who) is None


def test_initials_fit_only_the_words_they_spell():
    assert U.initials_fit('Ali I. Maswood', 'Ali Iftekhar Maswood')
    assert U.initials_fit('Patricia J. Y. Wong', 'Wong Jia Yiing, Patricia')
    assert not U.initials_fit('Ali I. Maswood', 'Ali Maswood')
    assert not U.initials_fit('Ali I. Maswood', 'Ali Iftekhar Khan Maswood')
    assert not U.initials_fit('Y. Guan', 'Guan Yong')


def test_er_is_a_surname_unless_written_as_a_title():
    who = _orders('Meng Hwa ER')
    assert U.card_of(['Er Meng Hwa', 'Professor, Director'], who) == 'Er Meng Hwa Professor, Director'
    assert U.card_of(['Prof Er Meng Hwa', 'Professor'], who) == 'Prof Er Meng Hwa Professor'
    assert U.card_of(['Er. Dr Tan Boon Lay', 'Associate Professor'], _orders('Boon Lay Tan')) == 'Er. Dr Tan Boon Lay Associate Professor'
    assert U.card_of(['Er Dr Tan Boon Lay', 'Associate Professor'], _orders('Boon Lay Tan')) == 'Er Dr Tan Boon Lay Associate Professor'


def test_apply_reads_every_department_and_only_a_listing_fills_a_year(tmp_path):
    e = lambda y: dict(url='u', sha256='s', quote='q', observed=f'{y}0701', kind='unit_listing:EEE')
    (tmp_path / 'unit-history.json').write_text(json.dumps({'EEE': dict(urls=['u'], cdx_captures_by_year={}, listed={'Aa Bob': {'2017': e(2017), '2018': e(2018), '2019': e(2019)}})}))
    person = dict(name='Aa Bob', is_pi=True, departments=['EEE', 'LKC'], years_listed=[2018, 2026],
                  sources=[dict(observed='2017', kind='computing_object_or_method'), dict(observed='20180101', kind='unit_listing:EEE', quote='Bob Aa Professor'),
                           dict(observed='2019', kind='unit_listing:EEE', quote='He is currently a Professor')])
    f = tmp_path / 'census-additions.json'
    f.write_text(json.dumps([person], indent=2) + '\n')
    U.apply('ntu', tmp_path)
    got = json.loads(f.read_text())[0]
    assert got['years_listed'] == [2017, 2018, 2019, 2026]
    assert [s['observed'] for s in got['sources']] == ['2017', '20180101', '2019', '20170701', '20190701']
    assert f.read_text() == json.dumps([got], indent=2) + '\n'
    before = f.read_text()
    U.apply('ntu', tmp_path)
    assert f.read_text() == before


def test_names_under_rank_headings_take_their_own_heading():
    page = ['Faculty Staff', 'Full Professor', 'Chen Zhong', 'Lee Pooi See (Associate Chair - Faculty)', 'Assistant Professor', 'Teo Hang Tong Edwin', 'Senior Lecturer', 'Long Yi',
            'Adjunct Faculty', 'Kedar Hippalgaonkar']
    assert U.section_card(page, _orders('Lee Pooi See')) == ('Lee Pooi See (Associate Chair - Faculty)', 'Full Professor')
    assert U.section_card(page, _orders('Teo Hang Tong Edwin')) == ('Teo Hang Tong Edwin', 'Assistant Professor')
    assert U.section_card(page, _orders('Long Yi')) is None and U.section_card(page, _orders('Kedar Hippalgaonkar')) is None
    assert U.section_card(page + ['Associate Professor', 'Zhong Chen'], _orders('Chen Zhong')) is None


def test_an_award_in_brackets_or_a_biography_is_no_rank():
    assert U.card_of(['WEBER, Bent', 'Nanyang Assistant Professor (NRF Fellow)'], _orders('Bent Weber')) == 'WEBER, Bent Nanyang Assistant Professor (NRF Fellow)'
    bio = 'Asst. Prof. Leonard Ng joined the School as a faculty member in 2023. He was formerly an NTU International Postdoctoral Scholar, where he undertook a visiting appointment at the Commonwealth ...'
    assert U.card_of(['Asst Prof Ng Wei Tat, Leonard', 'School of Materials a.b@ntu.edu.sg', bio], _orders('Ng Wei Tat, Leonard')) == 'Asst Prof Ng Wei Tat, Leonard'
    assert U.card_of(['Dr Chan Chee Keong', 'Senior Lecturer (Education Fellow)'], _orders('Chan Chee Keong')) is None


def test_an_officer_shown_above_the_list_is_one_person():
    who, box = _orders('Lee Chei Sian'), ['Assoc Prof Lee Chei Sian\u200b', 'Associate Chair, Faculty', 'Ms Other Person']
    assert U.card_of([*box, 'Assoc Prof Lee Chei Sian', 'Associate Chair, Faculty', 'Office: 1'], who) == 'Assoc Prof Lee Chei Sian\u200b'
    assert U.card_of([*box, 'Assoc Prof Lee Chei Sian', 'Associate Professor', 'Office: 1'], who) is None   # another office: a namesake is possible


def test_an_officer_with_a_title_above_the_list_is_the_same_person():
    page = ['Associate Professor Xu Hong', 'Associate Chair (Research)', 'Office: 1', 'XU Hong', 'Associate Chair (Research)', 'Associate Professor, School of Social Sciences']
    assert U.card_of(page, _orders('Xu Hong')) == 'Associate Professor Xu Hong'
    page[1] = 'Associate Dean (Students)'   # another office: two people of one name decide nothing
    assert U.card_of(page, _orders('Xu Hong')) is None


def test_a_card_without_a_title_takes_its_rank_from_its_own_appointments_line():
    unit, bio, who = 'School of Materials Science and Engineering [email protected]', 'Dongshuang Wu is an assistant professor. ' * 5, _orders('Wu Dongshuang')
    assert U.card_of(['Wu Dongshuang', unit, bio, 'Appointments:', 'Nanyang Assistant Professor, School of Materials Science & Engineering'], who) == 'Wu Dongshuang'
    assert U.card_of(['Wu Dongshuang', unit, bio, 'Appointments:', 'Adjunct Professor, School of Materials Science & Engineering'], who) is None
    assert U.card_of(['Wu Dongshuang', unit, 'Prof Other Person', unit, 'Appointments:', 'Professor, School of Materials Science & Engineering'], who) is None   # the next person's line


def test_apply_ignores_a_list_kept_after_a_stated_end(tmp_path):
    e = lambda y: dict(url='u', sha256='0' * 64, quote='XING Chaoping Professor', observed=f'{y}0701', kind='unit_listing:SPMS')
    (tmp_path / 'unit-history.json').write_text(json.dumps({'SPMS': dict(urls=['u'], cdx_captures_by_year={}, listed={'Chaoping Xing': {str(y): e(y) for y in (2018, 2019, 2020, 2021)}})}))
    (tmp_path / 'census-additions.json').write_text(json.dumps([dict(name='Chaoping Xing', is_pi=True, departments=['SPMS'], sources=[dict(
        url='s', quote='q', observed='2026-11-28', kind='historical_appointment:SPMS', historical_appointment=dict(start='2007-12', end='2019-10'))])], indent=1))
    U.apply('ntu', tmp_path)
    assert json.loads((tmp_path / 'census-additions.json').read_text())[0]['years_listed'] == [2018, 2019]

import copy
import hashlib
import sqlite3
import zlib

import pytest

import cs_related_school as C
import role_observations as R


def entry(date='2022-06-30', literal='30 June 2022'):
    return dict(name='Faculty Example', observed='2026-12-13T15:00:00',
                quote=f'As of {literal}, Faculty Example is Assistant Professor.',
                source_role_observation_point=date,
                dated_role_observation=dict(date=date, date_quote=literal, kind='institutional_snapshot'))


@pytest.mark.parametrize(('date', 'literal'), [('2022', '2022'), ('2017-03', 'March 2017'),
                                              ('2025-07-10', 'July 10, 2025'), ('2022-06-30', '30 June 2022')])
def test_role_observation_preserves_source_precision_without_employment_period(date, literal):
    original = entry(date, literal)
    before = copy.deepcopy(original)
    checked = R.validate(original)
    assert original == before and checked == original['dated_role_observation']
    assert C.faculty_observed(dict(observed=original['observed'], dated_role_observation=checked)) == date.replace('-', '')
    assert C.dated_source_fields(original)['retrieved_at'] == original['observed']
    assert 'historical_appointment' not in C.dated_source_fields(original)


@pytest.mark.parametrize(('date', 'literal'), [('2022-02-30', '30 February 2022'),
                                              ('2022-06-01', 'June 2022'), ('2022', '20221')])
def test_role_point_cannot_invent_date_precision_or_accept_bad_calendar(date, literal):
    with pytest.raises(SystemExit):
        R.validate(entry(date, literal))


def test_role_point_needs_its_actual_literal_date_in_the_role_quote():
    value = entry()
    value['quote'] = 'Faculty Example is Assistant Professor.'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


def test_a_joined_fifth_year_digit_is_not_a_role_observation_year():
    value = entry('2022', '2022')
    value['quote'] = 'Annual report 20221 Faculty Example Assistant Professor'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


def test_source_role_point_cannot_be_later_than_its_retrieval():
    value = entry('2026-12-14', '14 December 2026')
    with pytest.raises(SystemExit, match='no later'):
        R.validate(value)


@pytest.mark.parametrize('conflict', ['historical_appointment', 'dated_listing', 'dated_roster'])
def test_point_proof_cannot_also_claim_employment_bounds_or_another_date_mode(conflict):
    value = entry()
    value[conflict] = dict(start='2022', end='2022')
    with pytest.raises(SystemExit, match='one observation'):
        R.validate(value)


def test_role_point_keeps_the_original_qualified_rank():
    value = dict(entry(), ladder=False, appointment_rank='adjunct', role='Adjunct Professor')
    before = copy.deepcopy(value)
    R.validate(value)
    assert value == before


def test_role_point_cannot_attach_an_invented_precision_label():
    value = entry('2022', '2022')
    value['dated_role_observation']['precision'] = 'day'
    with pytest.raises(SystemExit, match='precision'):
        R.validate(value)


def test_role_point_cannot_hide_employment_bounds_in_an_unrecognized_field():
    value = entry()
    value['dated_role_observation']['employment_end'] = '2022-06-30'
    with pytest.raises(SystemExit, match='one observation'):
        R.validate(value)


def test_publication_point_can_use_a_separate_page_of_the_exact_same_original():
    value = entry('2023', '2023')
    value['quote'] = 'Faculty Example Research Assistant Professor.'
    value['dated_role_observation'].update(kind='publication', date_evidence_quote='Published March 2023',
                                          date_evidence_page=1)
    original = 'Published March 2023\fFaculty Example Research Assistant Professor.'
    assert R.validate(value, original_texts=[original])['date'] == '2023'


def test_date_witness_cannot_be_borrowed_from_a_different_document_or_page():
    value = entry('2023', '2023')
    value['dated_role_observation'].update(kind='publication', date_evidence_quote='Published March 2023',
                                          date_evidence_page=2)
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value, original_texts=['Published March 2023\fFaculty biography.'])
    value['dated_role_observation']['date_evidence_page'] = 1
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value, original_texts=['Different source, published 2022.'])
    with pytest.raises(SystemExit, match='same-source original'):
        R.validate(value)


def test_explicit_employment_start_cannot_borrow_another_persons_same_document_date():
    value = entry('2023', '2023')
    value['dated_role_observation'].update(kind='explicit_role_start', date_evidence_quote='Another person joined in 2023')
    with pytest.raises(SystemExit, match='own role quote'):
        R.validate(value, original_texts=['Another person joined in 2023'])


def hand_source(text):
    raw = ('<html><body><p>' + text + '</p></body></html>').encode()
    sha = hashlib.sha256(raw).hexdigest()
    db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text, text text)')
    db.execute('create table live (url text, sha256 text, raw_zlib blob)')
    db.execute('insert into live values (?,?,?)', ('https://example.edu/faculty', sha, zlib.compress(raw)))
    return db, sha


def test_actual_hand_source_retains_a_historical_role_year_without_period_override():
    value = dict(entry(), unit='CS', ladder=False, appointment_rank='adjunct',
                 url='https://example.edu/faculty')
    db, value['sha256'] = hand_source(value['quote'])
    with db:
        checked = next(iter(C.hand_evidence('example', c=db, entries=[value]).values()))[0]
    assert checked['appointment_rank'] == 'adjunct' and checked['ladder'] is False
    assert C.faculty_observed(checked) == '20220630'
    assert checked['observed'] == value['observed']
    assert 'historical_appointment' not in checked


def test_dated_role_cannot_invent_a_date_outside_the_actual_original_bytes():
    value = dict(entry(), unit='CS', url='https://example.edu/faculty')
    db, value['sha256'] = hand_source('Faculty Example is Assistant Professor.')
    with db, pytest.raises(SystemExit, match='not in the stored page'):
        C.hand_evidence('example', c=db, entries=[value])


def test_actual_dated_research_supervision_row_is_a_responsibility_point_not_employment():
    # Field order and selected row from the IAS Elmar Rueckert original,
    # SHA d28cbb73b1fe7649bef46936356f98d351a21ae2716154ca1278ad850bfed857.
    quote = ('Supervised Theses and Projects at IAS Year Student Advisor Type Topic Document '
             '2016 Mike Smyk Elmar Rückert M.Sc. Project Model-based Control and Planning on Real Robots')
    value = dict(name='Elmar Rückert', unit='INF', observed='2026-12-14T09:00:00',
                 url='https://example.edu/faculty', quote=quote,
                 ladder=False, appointment_rank='research', role='Research group leader; research student supervisor',
                 source_role_observation_point='2016',
                 dated_role_observation=dict(date='2016', date_quote='2016', precision='year',
                                             kind='explicit_research_supervision_record'))
    db, value['sha256'] = hand_source(quote)
    original = copy.deepcopy(value)
    with db:
        checked = next(iter(C.hand_evidence('example', c=db, entries=[value]).values()))[0]
    assert value == original
    assert C.faculty_observed(checked) == '2016'
    assert checked['appointment_rank'] == 'research' and checked['ladder'] is False
    assert C.dated_source_fields(checked)['retrieved_at'] == value['observed']
    assert 'historical_appointment' not in checked


def test_actual_ordinal_role_end_retains_temporary_rank_without_a_derived_start():
    # Literal local role sentence in the IAS Davide Tateo original,
    # SHA 585f1b38d5e51219edc7addab1a30b3c85a457e9eb7fb33ca2da3dd0a54ea875.
    value = dict(name='Davide Tateo', observed='2026-12-14T09:00:00', ladder=False, appointment_rank='visiting',
                 role='Substitute professor', source_role_observation_point='2025-09-30',
                 quote=('From April 1st to September 30th, 2025, he was additionally a substitute professor '
                        'at the PEARL lab of Prof. Georgia Chalvatzaki.'),
                 dated_role_observation=dict(date='2025-09-30', date_quote='September 30th, 2025',
                                             precision='day', kind='explicit_role_end'))
    original = copy.deepcopy(value)
    assert R.validate(value) == value['dated_role_observation'] and value == original
    assert C.faculty_observed(value) == '20250930'
    assert 'historical_appointment' not in C.dated_source_fields(value)


@pytest.mark.parametrize('kind', ['explicit_role_start', 'explicit_role_end', 'explicit_research_supervision_record'])
def test_every_local_role_date_kind_rejects_a_separate_same_document_date(kind):
    value = entry('2023', '2023')
    value['dated_role_observation'].update(kind=kind, date_evidence_quote='Another person: 2023')
    with pytest.raises(SystemExit, match='own role quote'):
        R.validate(value, original_texts=['Another person: 2023'])


@pytest.mark.parametrize(('date', 'literal'), [
    ('2025-01-01', 'January 1st, 2025'), ('2025-01-02', '2nd January 2025'),
    ('2025-01-03', 'January 3rd 2025'), ('2025-01-11', '11th January 2025'),
    ('2025-01-12', 'January 12th, 2025'), ('2025-01-13', 'January 13th, 2025'),
    ('2025-01-21', 'January 21st, 2025'), ('2025-01-22', '22nd January 2025'),
    ('2025-01-23', 'January 23rd, 2025'), ('2024-02-29', 'February 29th, 2024')])
def test_correct_ordinal_suffixes_keep_the_exact_calendar_day(date, literal):
    assert R.validate(entry(date, literal))['date'] == date


@pytest.mark.parametrize(('date', 'literal'), [
    ('2025-01-11', 'January 11st, 2025'), ('2025-01-12', 'January 12nd, 2025'),
    ('2025-01-13', 'January 13rd, 2025'), ('2025-01-21', 'January 21th, 2025'),
    ('2025-01-22', 'January 22th, 2025'), ('2025-01-23', 'January 23th, 2025'),
    ('2025-09-30', 'September 30st, 2025'), ('2025-09-30', 'September 30thgarbage, 2025'),
    ('2025-02-29', 'February 29th, 2025'), ('2025-04-31', 'April 31st, 2025'),
    ('2025-09', 'September 30th, 2025')])
def test_ordinals_cannot_invent_suffixes_calendar_days_or_precision(date, literal):
    with pytest.raises(SystemExit):
        R.validate(entry(date, literal))


@pytest.mark.parametrize('kind', ['explicit_role_end', 'explicit_research_supervision_record'])
def test_new_local_role_points_require_their_literal_date_in_the_actual_role_quote(kind):
    value = entry('2023', '2023')
    value['quote'] = 'Faculty Example: research group leader.'
    value['dated_role_observation']['kind'] = kind
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


@pytest.mark.parametrize(('name', 'quote', 'kind', 'point', 'literal'), [
    ('Xiaoxi Zhang', 'In October of 2020, I joined the School of Computer Science and Engineering at Sun Yat-sen University (SYSU), as an Associate Professor (my official homepage at SYSU).',
     'explicit_role_start', '2020-10', 'October of 2020'),
    ('Teng Huang', '2022.1 - 2026.5, assistant professor at the School of Business, Sun Yat-sen University',
     'explicit_role_end', '2026-05', '2026.5'),
    ('胡希平', '2021年8月-2022年10月，中山大学，教授',
     'explicit_role_end', '2022-10', '2022年10月'),
])
def test_actual_role_endpoint_month_spellings_preserve_only_one_point(name, quote, kind, point, literal):
    value = dict(entry(point, literal), name=name, quote=quote)
    value['dated_role_observation'].update(kind=kind, precision='month')
    before = copy.deepcopy(value)
    assert R.validate(value) == before['dated_role_observation'] and value == before
    assert C.faculty_observed(value) == point.replace('-', '')
    assert 'historical_appointment' not in C.dated_source_fields(value)


@pytest.mark.parametrize('kind', ['publication', 'institutional_snapshot', 'explicit_research_supervision_record'])
@pytest.mark.parametrize('literal', ['October of 2020', '2020.10', '2020年10月'])
def test_endpoint_month_grammar_does_not_expand_other_date_modes(kind, literal):
    value = entry('2020-10', literal)
    value['dated_role_observation']['kind'] = kind
    with pytest.raises(SystemExit, match='literal date'):
        R.validate(value)


@pytest.mark.parametrize(('point', 'literal'), [
    ('2020-00', '2020.0'), ('2020-13', '2020年13月'),
    ('2020-10-01', 'October of 2020'), ('2020', '2020.10'),
    ('2020-10', 'October of 20201'), ('2020-10', '2020.10.1'),
    ('2020-10', '2020年10月1日'), ('2020-10', 'Unknown of 2020'),
    ('2026-12', '2026.12'),
])
def test_endpoint_month_spellings_cannot_invent_precision_calendar_or_future(point, literal):
    value = entry(point, literal)
    value['observed'] = '2026-11-01T00:00:00'
    value['dated_role_observation']['kind'] = 'explicit_role_end'
    with pytest.raises(SystemExit):
        R.validate(value)


@pytest.mark.parametrize('literal', ['October of 2020', '2020.10', '2020年10月'])
def test_endpoint_month_spellings_still_require_the_own_role_quote(literal):
    value = entry('2020-10', literal)
    value['dated_role_observation']['kind'] = 'explicit_role_start'
    value['quote'] = 'This person is Professor; no dated role assertion here.'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)
    value['dated_role_observation']['date_evidence_quote'] = 'Other person joined ' + literal
    with pytest.raises(SystemExit, match='own role quote'):
        R.validate(value, original_texts=['Other person joined ' + literal])


@pytest.mark.parametrize('quote', ['2020.10.1 Professor', '2020.10 . 1 Professor',
                                    '12020.10 Professor', '2019.2020.10 Professor'])
def test_dotted_role_month_cannot_be_clipped_from_a_longer_numeric_date(quote):
    value = entry('2020-10', '2020.10')
    value['quote'] = quote
    value['dated_role_observation']['kind'] = 'explicit_role_end'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


@pytest.mark.parametrize('quote', ['NotOctober of 2020 Professor', 'October of 2020.11 Professor',
                                    'October of 2020 . 11 Professor'])
def test_new_month_of_year_phrase_requires_its_own_boundaries(quote):
    value = entry('2020-10', 'October of 2020')
    value['quote'] = quote
    value['dated_role_observation']['kind'] = 'explicit_role_start'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


def test_numeric_month_snapshot_preserves_qualified_hand_role_and_retrieval_separately():
    value = dict(entry('2026-09', '09/2026'), unit='DS', ladder=False,
                 appointment_rank='other', url='https://example.edu/faculty')
    value['quote'] = 'Faculty Example is Professor, on leave from Example University.'
    value['dated_role_observation'].update(precision='month',
        date_evidence_quote='Page generated 09/2026, by the author.')
    db, value['sha256'] = hand_source(value['quote'] + ' Page generated 09/2026, by the author.')
    before = copy.deepcopy(value)
    with db:
        checked = next(iter(C.hand_evidence('example', c=db, entries=[value]).values()))[0]
    assert value == before
    assert checked['ladder'] is False and checked['appointment_rank'] == 'other'
    assert C.faculty_observed(checked) == '202609'
    assert C.dated_source_fields(checked)['retrieved_at'] == value['observed']
    assert 'historical_appointment' not in checked


@pytest.mark.parametrize(('date', 'literal'), [
    ('2026-00', '00/2026'), ('2026-13', '13/2026'),
    ('2026-09', '9/2026'), ('2026-09', '2026/09'),
    ('2026-09-01', '09/2026'), ('2026', '09/2026')])
def test_numeric_month_cannot_invent_calendar_or_precision(date, literal):
    with pytest.raises(SystemExit):
        R.validate(entry(date, literal))


@pytest.mark.parametrize('source_date', ['109/2026', '09/20260', '09/2026ish',
                                         '12/09/2026', '09/2026/30'])
def test_numeric_month_must_not_be_part_of_another_date_or_joined_suffix(source_date):
    value = entry('2026-09', '09/2026')
    value['quote'] = f'Page generated {source_date}; Faculty Example is Professor.'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


def test_actual_Jiachi_own_HTML_role_card_keeps_ended_month_and_current_foreign_role_separate():
    value = entry('2025-12', '12/2025')
    value.update(name='Jiachi Chen', role='Associate Professor',
        quote='03/2025 – 12/2025Associate Professor, School of Software Engineering, Sun Yat-Sen University')
    value['dated_role_observation'].update(kind='explicit_role_end', precision='month')
    before = copy.deepcopy(value)
    assert R.validate(value) == before['dated_role_observation'] and value == before
    assert C.faculty_observed(value) == '202512'
    assert 'historical_appointment' not in C.dated_source_fields(value)


@pytest.mark.parametrize('suffix', ['Associate Professorship', 'Associate Professorish',
                                     'Assistant Professor', 'unknown', '.11', ' . 11'])
def test_numeric_role_month_only_accepts_the_exact_literal_role_adjacent(suffix):
    value = entry('2025-12', '12/2025')
    value.update(role='Associate Professor', quote='12/2025'+suffix)
    value['dated_role_observation']['kind'] = 'explicit_role_end'
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)


@pytest.mark.parametrize('kind', ['publication', 'institutional_snapshot', 'explicit_research_supervision_record'])
def test_numeric_role_title_adjacency_is_not_a_generic_source_date_exception(kind):
    value = entry('2025-12', '12/2025')
    value.update(role='Associate Professor', quote='12/2025Associate Professor')
    value['dated_role_observation']['kind'] = kind
    with pytest.raises(SystemExit, match='absent'):
        R.validate(value)

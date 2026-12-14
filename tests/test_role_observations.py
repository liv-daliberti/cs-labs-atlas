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

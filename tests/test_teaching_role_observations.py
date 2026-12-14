import copy
import hashlib
import sqlite3
import zlib

import pytest

import cs_related_school as C
import teaching_role_observations as R


def example():
    raw = b"<html><body><p>Eun-Young Kang</p><h2>Teaching</h2><ul><li>Software verification (MS: Fall '17, '18 in English at SYSU)</li></ul></body></html>"
    sha = hashlib.sha256(raw).hexdigest()
    e = dict(name='Eun-Young Kang', unit='sysu', url='https://example.edu/kang', sha256=sha,
             observed='2026-12-14T06:43:26', quote="Fall '17, '18 in English at SYSU",
             role='Teaching responsibility; appointment rank unassigned', appointment_rank='other', ladder=False,
             source_role_observation_point='2018',
             teaching_role_observation=dict(format='owned_primary_teaching_history_short_year', date='2018',
                 precision='year', date_quote="'18", person_name_quote='Eun-Young Kang',
                 person_header_quote='Eun-Young Kang', school_label_quote='SYSU', teaching_heading_quote='Teaching',
                 course_record_quote="Software verification (MS: Fall '17, '18 in English at SYSU)",
                 observes='teaching_responsibility_only_not_appointment_rank'))
    receipt = dict(url=e['url'], sha256=sha, status=200, fetched_at=e['observed'])
    return e, raw, receipt


def test_one_actual_teaching_year_never_dates_a_professor_rank_or_interval():
    e, raw, receipt = example(); before = copy.deepcopy(e)
    assert R.validate(e, 'sysu', raw_html=raw, receipt=receipt) == e['teaching_role_observation'] and e == before
    assert C.faculty_observed(e) == '2018'
    assert C.dated_source_fields(e) == dict(teaching_role_observation=e['teaching_role_observation'], retrieved_at=e['observed'])
    assert e['appointment_rank'] == 'other' and e['ladder'] is False and 'historical_appointment' not in e


@pytest.mark.parametrize('change', ['person', 'header', 'school', 'course', 'heading', 'year', 'precision',
                                  'rank', 'ladder', 'role', 'future', 'point', 'extra_field', 'bounds',
                                  'different_url', 'hash', 'receipt', 'status', 'duplicate_course', 'wrong_section'])
def test_teaching_point_cannot_be_borrowed_promoted_or_fabricated(change):
    e, raw, receipt = example(); p = e['teaching_role_observation']
    if change == 'person':p['person_name_quote'] = 'Someone Else'
    elif change == 'header':p['person_header_quote'] = 'Someone Else'
    elif change == 'school':p['school_label_quote'] = 'NSYSU'
    elif change == 'course':p['course_record_quote'] = "A different course (MS: Fall '18 at SYSU)"
    elif change == 'heading':p['teaching_heading_quote'] = 'Publications'
    elif change == 'year':p['date'] = '1918'
    elif change == 'precision':p['precision'] = 'day'
    elif change == 'rank':e['appointment_rank'] = 'ladder'
    elif change == 'ladder':e['ladder'] = True
    elif change == 'role':e['role'] = 'Associate Professor'
    elif change == 'future':e['observed'] = receipt['fetched_at'] = '2017-12-01'
    elif change == 'point':e['source_role_observation_point'] = '2026'
    elif change == 'extra_field':p['start'] = '2017'
    elif change == 'bounds':e['historical_appointment'] = {}
    elif change == 'different_url':receipt['url'] = 'https://example.edu/another'
    elif change == 'hash':e['sha256'] = receipt['sha256'] = '0'*64
    elif change == 'receipt':receipt['fetched_at'] = '2026-01-01'
    elif change == 'status':receipt['status'] = 403
    elif change == 'duplicate_course':raw = raw.replace(b'</ul>', b"<li>Software verification (MS: Fall '17, '18 in English at SYSU)</li></ul>")
    elif change == 'wrong_section':raw = raw.replace(b'<ul>', b'<h2>Publications</h2><ul>')
    if change in {'duplicate_course','wrong_section'}:e['sha256'] = receipt['sha256'] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(SystemExit):R.validate(e, 'sysu', raw_html=raw, receipt=receipt)


@pytest.mark.parametrize('field', ['dated_listing','dated_roster','dated_role_observation','structured_role_observation'])
def test_even_empty_other_date_modes_fail(field):
    e, raw, receipt = example();e[field] = {}
    with pytest.raises(SystemExit):R.validate(e, 'sysu', raw_html=raw, receipt=receipt)


def test_hand_reader_binds_the_real_source_receipt_and_preserves_other_rank():
    e, raw, receipt = example(); db = sqlite3.connect(':memory:')
    db.execute('create table captures (sha256 text,text text)')
    db.execute('create table live (url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    db.execute('insert into live values(?,?,?,?,?)',(e['url'],200,e['sha256'],zlib.compress(raw),e['observed']))
    checked = next(iter(C.hand_evidence('sysu',db,entries=[e]).values()))[0]
    assert C.faculty_observed(checked) == '2018' and checked['appointment_rank'] == 'other' and checked['ladder'] is False
    db.execute('update live set fetched_at=?',('2026-01-01',))
    with pytest.raises(SystemExit,match='receipt'):C.hand_evidence('sysu',db,entries=[e])


def test_a_name_from_a_later_section_cannot_own_the_earlier_course():
    e, raw, receipt = example()
    raw = raw.replace(b'<p>Eun-Young Kang</p>',b'').replace(b'</body>',b'<p>Eun-Young Kang</p></body>')
    e['sha256'] = receipt['sha256'] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(SystemExit,match='precede'):R.validate(e,'sysu',raw_html=raw,receipt=receipt)


def test_a_family_name_fragment_cannot_replace_the_actual_full_profile_name():
    e, raw, receipt = example();e['name'] = 'Kang';e['teaching_role_observation']['person_name_quote'] = 'Kang'
    with pytest.raises(SystemExit,match='full person'):R.validate(e,'sysu',raw_html=raw,receipt=receipt)


@pytest.mark.parametrize('suffix', ['.03',' . 03','/03','a',"'19",'0'])
def test_short_year_must_be_complete_in_the_course_and_selected_quote(suffix):
    e, raw, receipt = example();p=e['teaching_role_observation']
    raw=raw.replace(b"'18",("'18"+suffix).encode())
    p['course_record_quote']=p['course_record_quote'].replace("'18","'18"+suffix)
    e['quote']=e['quote'].replace("'18","'18"+suffix)
    e['sha256']=receipt['sha256']=hashlib.sha256(raw).hexdigest()
    with pytest.raises(SystemExit,match='same literal course'):R.validate(e,'sysu',raw_html=raw,receipt=receipt)


@pytest.mark.parametrize('field',['start','end','valid_from','valid_to','periods','employment_start',
                                  'employment_end','start_date','end_date','faculty_period','faculty_periods',
                                  'appointment_start','appointment_end'])
def test_teaching_point_cannot_coexist_with_even_empty_employment_bound_fields(field):
    e,raw,receipt=example();e[field]=[]
    with pytest.raises(SystemExit,match='without another date mode or bounds'):R.validate(e,'sysu',raw_html=raw,receipt=receipt)

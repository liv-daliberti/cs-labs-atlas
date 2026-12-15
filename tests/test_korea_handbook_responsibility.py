"""Original department/date/table scope and responsibility are inseparable."""
import copy
import hashlib
import json
import sqlite3
import subprocess
import zlib

import pytest

import cs_related_school as C
import korea_handbook_responsibility as K
import research_group_leadership as L


COVER = '2022학년도 후기\n대학원 신입생\n오리엔테이션\n2022. 8.'
HEADER = ('Ⅱ. 교수진 및 연구실\n정보대학 대학원 컴퓨터학과\n'
          '연구실명 지도교수 구내번호 메일주소 교수연구실 학생연구실')
ROWS = ['그래픽스 김창헌 3199 chkim@korea.ac.kr 우정관 411 우정관 407B 3574',
        '정보.컴퓨팅 이원규 2391 lee@inc.korea.ac.kr',
        '고신뢰소프트웨어 차성덕 4844 scha@korea.ac.kr 과도관 617B 과도관 614B 3585',
        '컴퓨터 비전 연구실 김승룡 4608 seungryong_kim@korea.ac.kr 과도관 404C 과도관 309C -',
        '운영체제 유혁 3198 hxy@os.korea.ac.kr 우정관 310 우정관 308 3639']


def case(monkeypatch, tmp_path):
    # Extraction is isolated for a small unit fixture; production replays the
    # pinned complete original PDF through pdftotext, not retained derived text.
    raw = b'%PDF-original-fixture'
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(K, 'SHA', digest)
    pages = [COVER, '', '', '', HEADER + '\n' + '\n'.join(ROWS)]
    monkeypatch.setattr(K.subprocess, 'run', lambda *a, **kw:
        subprocess.CompletedProcess(a, 0, '\f'.join(pages).encode(), b''))
    con = sqlite3.connect(':memory:')
    con.execute('create table captures(text text,sha256 text)')
    con.execute('create table live(url text,sha256 text,status int,raw_zlib blob,fetched_at text)')
    stamp = '2026-12-12T13:31:13'
    con.execute('insert into live values(?,?,?,?,?)', (K.URL, digest, 200, zlib.compress(raw), stamp))
    entry = dict(name='김승룡', pi='김승룡', unit='CSE', url=K.URL, sha256=digest, observed=stamp,
        role=ROWS[3].split(' 과도관')[0], quote=ROWS[3].split(' 과도관')[0],
        appointment_rank='other', ladder=False, kind='own_group',
        stage2_review=True, years_listed=[], source_year=None, source_role_observation_point='2022',
        dated_role_observation=dict(date='2022', date_quote='2022', precision='year', kind='institutional_snapshot',
            date_evidence_quote='2022. 8.', date_evidence_page=1),
        research_group_leadership=dict(format=K.FORMAT, source_name='김승룡',
            lab='컴퓨터 비전 연구실', email='seungryong_kim@korea.ac.kr', physical_page=5, year='2022'))
    aliases = tmp_path/'aliases.json'
    monkeypatch.setattr(K.P, 'data', lambda *a: aliases)
    return entry, con, pages, aliases


def test_original_named_adviser_is_a2022_other_rank_point(monkeypatch, tmp_path):
    entry, con, _, _ = case(monkeypatch, tmp_path)
    before = copy.deepcopy(entry)
    assert L.validate('korea', entry, con) == entry['research_group_leadership']
    assert C.faculty_observed(entry) == '2022'
    assert C._group_role_match(dict(entry, hand=True), entry)
    assert entry == before


def test_native_hand_reader_retains_validated_point_for_pi_basis_matching(monkeypatch, tmp_path):
    entry, con, _, _ = case(monkeypatch, tmp_path)
    result = C.hand_evidence('korea', con, entries=[entry])
    faculty = next(iter(result.values()))[0]
    assert faculty['source_role_observation_point'] == '2022'
    assert C._group_role_match(faculty, entry)


@pytest.mark.parametrize('name', list(K.SUBJECTS))
def test_four_exact_named_rows(name):
    lab, email = K.SUBJECTS[name]
    assert name in K.document_row([COVER, '', '', '', HEADER+'\n'+'\n'.join(ROWS)], name, lab, email)


def test_wrapped_office_columns_do_not_enter_the_literal_role_quote():
    assert K.document_row([COVER, '', '', '', HEADER+'\n'+ROWS[1]+' 1337'],
        '이원규', *K.SUBJECTS['이원규']) == '정보.컴퓨팅 이원규 2391 lee@inc.korea.ac.kr'


@pytest.mark.parametrize('change', ['cover', 'department', 'header', 'page', 'neighbor', 'duplicate'])
def test_cannot_borrow_adjacent_person_department_or_date(change):
    pages = [COVER, '', '', '', HEADER+'\n'+'\n'.join(ROWS)]
    if change == 'cover': pages[0] = pages[0].replace('2022', '2026')
    elif change == 'department': pages[4] = pages[4].replace('컴퓨터학과', '인공지능학과')
    elif change == 'header': pages[4] = pages[4].replace('지도교수', '성명')
    elif change == 'page': pages.insert(4, '')
    elif change == 'neighbor': pages[4] = pages[4].replace('컴퓨터 비전 연구실 김승룡', '컴퓨터 비전 연구실 김창헌')
    else: pages[4] += '\n'+ROWS[3]
    with pytest.raises(SystemExit): K.document_row(pages, '김승룡', *K.SUBJECTS['김승룡'])


@pytest.mark.parametrize('change', ['rank', 'period', 'point', 'page', 'row', 'source', 'retrieval', 'hash', 'raw'])
def test_native_entry_cannot_upgrade_rank_or_invent_source_or_interval(monkeypatch, tmp_path, change):
    entry, con, _, _ = case(monkeypatch, tmp_path)
    if change == 'rank': entry['appointment_rank'] = 'ladder'
    elif change == 'period': entry['start'] = '2019'
    elif change == 'point': entry['dated_role_observation']['date'] = '2026'
    elif change == 'page': entry['research_group_leadership']['physical_page'] = 6
    elif change == 'row': entry['quote'] = ROWS[0]
    elif change == 'source': entry['url'] = 'https://example.org/another.pdf'
    elif change == 'retrieval': entry['observed'] = '2026-12-14'
    elif change == 'hash': entry['sha256'] = '0'*64
    else: con.execute('update live set raw_zlib=?', (zlib.compress(b'%PDF-different'),))
    with pytest.raises(SystemExit): L.validate('korea', entry, con)


def test_english_name_requires_exact_reviewed_source_row_not_romanization(monkeypatch, tmp_path):
    entry, con, _, aliases = case(monkeypatch, tmp_path)
    entry['name'] = entry['pi'] = 'Seungryong Kim'
    aliases.write_text(json.dumps({'source_names': []}))
    with pytest.raises(SystemExit, match='source-name binding'): L.validate('korea', entry, con)
    group = dict(canonical_name='Seungryong Kim', identity_status='resolved', evidence=[dict(
        receipt_kind='dated_evidence', url=K.URL, sha256=K.SHA, profile=None, name_listed='김승룡')])
    aliases.write_text(json.dumps({'source_names': [group]}))
    assert L.validate('korea', entry, con) == entry['research_group_leadership']


def test_compiled_basis_must_retain_same_source_date_and_row(monkeypatch, tmp_path):
    entry, _, _, _ = case(monkeypatch, tmp_path)
    for key, value in [('quote', ROWS[0]), ('source_role_observation_point', '2026'), ('url', 'https://example.org')]:
        altered = copy.deepcopy(entry)
        altered[key] = value
        assert not C._group_role_match(dict(entry, hand=True), altered)

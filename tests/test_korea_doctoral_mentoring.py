"""A named doctoral mentoring row never borrows another appointment or mentee."""
import copy
import hashlib
import json
import sqlite3
import subprocess
import zlib

import pytest

import cs_related_school as C
import korea_doctoral_mentoring as K


def case(monkeypatch):
    con = sqlite3.connect(':memory:')
    con.execute('create table captures(text text,sha256 text)')
    con.execute('create table live(url text,sha256 text,status int,raw_zlib blob,fetched_at text)')
    stamp = '2026-12-15T01:46:20'

    def saved(url, raw):
        digest = hashlib.sha256(raw).hexdigest()
        con.execute('insert into live values(?,?,?,?,?)', (url, digest, 200, zlib.compress(raw), stamp))
        return dict(url=url, sha256=digest, observed=stamp)

    public = dict(displayName=K.PERSON, website=dict(websites=[dict(
        source=K.ORCID, visibility=dict(visibility='PUBLIC'), url=dict(value=K.ROOT))]))
    pub = saved('https://orcid.org/' + K.ORCID + '/public-record.json', json.dumps(public).encode())
    home = saved(K.ROOT, b'<p>Insup Lee</p><a href="files/cv_insuplee.pdf">CV</a>')
    cv = saved(K.CV, b'%PDF-unit-fixture-only')
    monkeypatch.setattr(K, 'CV_SHA', cv['sha256'])
    pages = ['Nov 2026\nInsup Lee\nPh.D. in Cybersecurity (Advisors: Sangjin Lee and Seokhie Hong)\n'
             'Sep 2019 - Aug 2026\nKAIST AI\n'
             'Postdoctoral Researcher, LLM Innovation Research Center (Advisor: Dongsu Han)',
             'Publications',
             'Teaching Experience\n• ' + K.ROLE_QUOTE + '\nMentoring Experience\n• ' + K.MENTOR_QUOTE
             + '\n• Seonwoo Kim (Major at Ministry of National Defense) Feb 2026 – Present\nReference']
    monkeypatch.setattr(K.subprocess, 'run', lambda *a, **kw:
        subprocess.CompletedProcess(a, 0, '\f'.join(pages).encode(), b''))
    proof = dict(format=K.FORMAT, source_orcid=K.ORCID, role_point=K.POINT,
        document_date=K.DOCUMENT_DATE, role_physical_page=3, mentoring_physical_page=3,
        mentee='Sujin Park', mentee_role='Ph.D. Student at Korea University',
        mentoring_start_quote='Jun 2025', mentoring_end_quote='Present',
        ownership=dict(public_record=pub, website_index=0, homepage=home, literal_cv_href='files/cv_insuplee.pdf'))
    entry = dict(name=K.PERSON, pi=K.PERSON, unit='korea', role='Lecturer', quote=K.ROLE_QUOTE,
        **cv, ladder=False, appointment_rank='teaching', kind='advises_phd', stage2_review=True,
        years_listed=[], source_year=None, dated_role_observation=copy.deepcopy(K.ROLE_DATE),
        source_role_observation_point=K.POINT, doctoral_research_mentorship=proof)
    return entry, con, pages


def test_exact_doctoral_relationship_preserves_qualified_historical_point(monkeypatch):
    entry, con, _ = case(monkeypatch)
    before = copy.deepcopy(entry)
    assert K.validate('korea', entry, con) == entry[K.FIELD]
    assert C.faculty_observed(entry) == '202509'
    assert C._group_role_match(entry, entry)
    assert entry == before


def test_actual_hand_reader_keeps_source_proof_point_and_basis_binding(monkeypatch):
    entry, con, _ = case(monkeypatch)
    faculty = C.hand_evidence('korea', con, entries=[entry])['insup lee'][0]
    assert faculty['appointment_rank'] == 'teaching' and not faculty['ladder']
    assert faculty[K.FIELD] == entry[K.FIELD]
    assert faculty['source_role_observation_point'] == '2025-09'
    assert C.faculty_observed(faculty) == '202509'
    assert C._group_role_match(faculty, entry)
    altered = copy.deepcopy(entry)
    altered[K.FIELD]['mentee'] = 'Another Student'
    assert not C._group_role_match(faculty, altered)


@pytest.mark.parametrize('change', ['ordinary', 'research', 'current', 'year', 'period', 'group',
    'subject', 'military', 'masters', 'different_school', 'extra_students', 'wrong_url', 'retrieval', 'hash'])
def test_cannot_change_rank_date_subject_relationship_or_source(monkeypatch, change):
    e, con, _ = case(monkeypatch)
    if change == 'ordinary': e['ladder'] = True; e['appointment_rank'] = 'ladder'
    elif change == 'research': e['appointment_rank'] = 'research'
    elif change == 'current': e['source_role_observation_point'] = '2026-11'
    elif change == 'year': e['dated_role_observation']['date'] = '2025'
    elif change == 'period': e['periods'] = [['2025', '2026']]
    elif change == 'group': e['kind'] = 'own_group'
    elif change == 'subject': e['name'] = 'Insup Lee 0001'
    elif change == 'military': e[K.FIELD]['mentee'] = 'Seonwoo Kim'
    elif change == 'masters': e[K.FIELD]['mentee_role'] = 'M.S. Student at Korea University'
    elif change == 'different_school': e[K.FIELD]['mentee_role'] = 'Ph.D. Student at KAIST'
    elif change == 'extra_students': e['research_student_supervision'] = [{'name': 'Sujin Park'}]
    elif change == 'wrong_url': e['url'] = 'https://example.org/cv.pdf'
    elif change == 'retrieval': e['observed'] = '2026-12-14T01:46:20'
    else: e['sha256'] = '0' * 64
    with pytest.raises(SystemExit): K.validate('korea', e, con)


@pytest.mark.parametrize('change', ['document_date', 'role_school', 'role_term', 'mentor_name',
    'mentor_degree', 'mentor_school', 'mentor_start', 'mentoring_header', 'duplicate', 'page', 'phd_context', 'foreign_context'])
def test_complete_pdf_sections_and_actual_same_row_are_required(monkeypatch, change):
    e, con, pages = case(monkeypatch)
    if change == 'document_date': pages[0] = pages[0].replace('Nov 2026', 'Nov 2024')
    elif change == 'role_school': pages[2] = pages[2].replace('Fall 2025), Korea University', 'Fall 2025), KAIST')
    elif change == 'role_term': pages[2] = pages[2].replace('Sep 2025 - Feb 2026', 'Sep 2026 - Feb 2027')
    elif change == 'mentor_name': pages[2] = pages[2].replace('Sujin Park', 'Seonwoo Kim')
    elif change == 'mentor_degree': pages[2] = pages[2].replace('Ph.D. Student', 'M.S. Student')
    elif change == 'mentor_school': pages[2] = pages[2].replace('Student at Korea University', 'Student at KAIST')
    elif change == 'mentor_start': pages[2] = pages[2].replace('Jun 2025', 'Oct 2025')
    elif change == 'mentoring_header': pages[2] = pages[2].replace('Mentoring Experience', 'Coauthors')
    elif change == 'duplicate': pages[2] = pages[2].replace('Reference', '• ' + K.MENTOR_QUOTE + '\nReference')
    elif change == 'page': pages.insert(2, '')
    elif change == 'phd_context': pages[0] = pages[0].replace('Ph.D. in Cybersecurity', 'Professor in Cybersecurity')
    else: pages[0] = pages[0].replace('KAIST AI', 'Korea University')
    with pytest.raises(SystemExit): K.validate('korea', e, con)


@pytest.mark.parametrize('change', ['creator', 'visibility', 'website', 'child'])
def test_ownership_is_same_self_public_and_literal_cv_child(monkeypatch, change):
    e, con, _ = case(monkeypatch)
    owner = e[K.FIELD]['ownership']
    if change == 'child': owner['literal_cv_href'] = 'cv.pdf'
    else:
        record = dict(displayName=K.PERSON, website=dict(websites=[dict(source=K.ORCID,
            visibility=dict(visibility='PUBLIC'), url=dict(value=K.ROOT))]))
        if change == 'creator': record['website']['websites'][0]['source'] = 'another-person'
        elif change == 'visibility': record['website']['websites'][0]['visibility']['visibility'] = 'LIMITED'
        else: record['website']['websites'][0]['url']['value'] = 'https://example.org/'
        raw = json.dumps(record).encode();digest = hashlib.sha256(raw).hexdigest()
        con.execute('update live set sha256=?,raw_zlib=? where url=?',
                    (digest, zlib.compress(raw), owner['public_record']['url']))
        owner['public_record']['sha256'] = digest
    with pytest.raises(SystemExit): K.validate('korea', e, con)

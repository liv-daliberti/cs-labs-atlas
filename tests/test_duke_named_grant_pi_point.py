"""The named closed Duke grant proves a qualified historical point only."""
import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C
import duke_named_grant_pi_point as D
from role_observations import validate as role_date


def example(monkeypatch, changes=None):
    changes = changes or {}
    grant = f'''<h1 class="entity-title">{D.TITLE}</h1><div class="entity-type">Research Grant</div>
      <div>Duke Scholars</div><a class="contributor-author-card-link" href="{D.PROFILE_HREF}">
      <span class="contributor-author-card-text-1st-line">{changes.get('pi_role', D.ROLE)}</span>
      <span class="contributor-author-card-text-2nd-line">{changes.get('pi_name', D.NAME)}</span>
      <span class="contributor-author-card-text-3rd-line">{D.ADMIN}</span></a>'''
    for label, value in [('Administered By', changes.get('admin', D.ADMIN)),
                         ('Awarded By', D.AWARDER), ('Start Date', D.GRANT_PERIOD['start_quote']),
                         ('End Date', changes.get('end', D.GRANT_PERIOD['end_quote']))]:
        grant += f'<h2 class="entity-detail-block-header">{label}</h2><div>{value}</div>'
    header = f'<h1><span class="pr-3">{D.NAME}</span></h1><div class="sub-h1">{D.QUALIFIED_ROLE}</div>'
    research = header + f'''<span class="block"><h3><a href="{changes.get('grant_link', D.GRANT_HREF)}">{D.TITLE}</a></h3>
      <span>Research</span><span>{changes.get('own_role', D.ROLE)} · </span>
      <span>Awarded by {D.AWARDER} · </span><span class="y">2022 - 2026</span></span>'''
    qualification = header + f'''<div><h2 id="current-positions">Current Duke Appointments &amp; Affiliations</h2>
      <div><span class="t">{D.QUALIFIED_ROLE}</span><span class="y">{changes.get('qualification', D.QUALIFIED_YEARS)}</span>
      <a class="just-link-color">{D.ADMIN}</a><a class="just-link-color">Pratt School of Engineering</a></div></div>'''
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for constant, text in [('GRANT', grant), ('RESEARCH', research), ('QUALIFICATION', qualification)]:
        raw = text.encode()
        receipt = dict(getattr(D, constant), sha256=hashlib.sha256(raw).hexdigest())
        monkeypatch.setattr(D, constant, receipt)
        db.execute('insert into live values(?,?,?,?,?)',
                   (receipt['url'], 200, receipt['sha256'], zlib.compress(raw), receipt['observed']))
    proof = dict(format=D.FORMAT, source_name=D.NAME, project_title=D.TITLE,
                 administering_unit=D.ADMIN, awarder=D.AWARDER,
                 source_grant_period=copy.deepcopy(D.GRANT_PERIOD),
                 owned_research_profile=copy.deepcopy(D.RESEARCH),
                 qualified_appointment=copy.deepcopy(D.QUALIFICATION),
                 qualification_role=D.QUALIFIED_ROLE, qualification_years_as_printed=D.QUALIFIED_YEARS,
                 point=copy.deepcopy(D.POINT))
    entry = dict(name=D.NAME, unit='duke', **D.GRANT, quote=D.QUOTE, role=D.ROLE,
                 ladder=False, appointment_rank='teaching', source_role_observation_point=D.POINT['date'],
                 dated_role_observation=copy.deepcopy(D.POINT), academic_research_responsibility=proof)
    return entry, db


def test_historical_award_point_keeps_qualified_rank_and_source_period(monkeypatch, tmp_path):
    entry, db = example(monkeypatch)
    before = copy.deepcopy(entry)
    assert A.validate('duke', entry, db) == entry[A.PROOF]
    assert entry == before
    hand = C.hand_evidence('duke', db, entries=[entry])['mark l palmeri'][0]
    assert hand['appointment_rank'] == 'teaching' and hand['ladder'] is False
    assert C.faculty_observed(hand) == '20220515'
    assert hand['observed'] == D.GRANT['observed']
    assert hand[A.PROOF]['source_grant_period']['end'] == '2026-07-31'
    basis = dict(entry, pi=D.NAME, kind=D.KIND, stage2_review=True)
    assert C._group_role_match(hand, basis)
    path = tmp_path / 'pi-basis-evidence.json'
    path.write_text(json.dumps([basis]))
    monkeypatch.setattr(C.P, 'data', lambda *args: path)
    monkeypatch.setattr(C.W, 'con', lambda *args: db)
    assert C.reviewed_pi_basis('duke')['mark l palmeri'] == [basis]
    assert not any(k in hand for k in ('start', 'end', 'historical_appointment', 'periods'))


@pytest.mark.parametrize('with_basis', [True, False])
def test_native_review_requires_qualified_responsibility_and_uses2022_not_retrieval(monkeypatch, tmp_path, with_basis):
    entry, db = example(monkeypatch)
    basis = dict(entry, pi=D.NAME, kind=D.KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/fixture/mark'
    files = {'cs-related-candidates.json': [dict(name=D.NAME, aliases=[], source='dblp_affiliation', dblp=pid)],
             'dblp-affiliated.json': dict(persons=[dict(pid=pid, n_window=10, affiliations=[])]),
             'census-faculty.json': dict(faculty=[]), 'cs-related-hand.json': [entry],
             'pi-basis-evidence.json': [basis] if with_basis else []}
    for name, value in files.items():
        (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: None)
    C.review('duke')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    additions = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if with_basis:
        row, = additions
        assert row['rank'] == 'teaching' and row['is_pi']
        assert row['pi_basis']['source_role_observation_point'] == '2022-05-15'
        assert row['pi_basis']['observed'] == '20220515'
        assert row['pi_basis']['retrieved_at'] == D.GRANT['observed']
        assert row['pi_basis']['kind'] == D.KIND
        assert not any(k in row['pi_basis'] for k in ('start', 'end', 'historical_appointment'))
    else:
        assert additions == []


@pytest.mark.parametrize('field,value', [('pi_role', 'Co-Principal Investigator'),
    ('pi_name', 'Another Investigator'), ('admin', 'University of Arkansas for Medical Sciences'),
    ('end', 'July 31, 2027'), ('own_role', 'Co Investigator'),
    ('grant_link', '/grant/261139'), ('qualification', '2023 - Present')])
def test_rejects_wrong_person_role_host_project_and_qualification_overlap(monkeypatch, field, value):
    entry, db = example(monkeypatch, {field: value})
    with pytest.raises(SystemExit):
        A.validate('duke', entry, db)


@pytest.mark.parametrize('change', ['name', 'school', 'unit', 'ordinary', 'research_rank', 'source_hash',
    'source_time', 'current2026', 'project_end', 'qualification_role', 'qualification_period',
    'grant_period', 'grant_title', 'source_kind', 'wrong_PI', 'wrong_kind', 'unreviewed', 'lab'])
def test_rejects_rank_current_status_date_and_source_loans(monkeypatch, change):
    entry, db = example(monkeypatch)
    proof = entry[A.PROOF]
    key = 'duke'
    if change == 'name': entry['name'] = 'Another Person'
    elif change == 'school': key = 'cuhksz'
    elif change == 'unit': entry['unit'] = 'BME'
    elif change == 'ordinary': entry.update(ladder=True, appointment_rank='ladder')
    elif change == 'research_rank': entry['appointment_rank'] = 'research'
    elif change == 'source_hash': entry['sha256'] = 'a' * 64
    elif change == 'source_time': entry['observed'] = '2026-12-14T17:36:50'
    elif change == 'current2026': entry['source_role_observation_point'] = '2026'
    elif change == 'project_end': entry['source_role_observation_point'] = '2026-07-31'
    elif change == 'qualification_role': proof['qualification_role'] = 'Professor'
    elif change == 'qualification_period': proof['qualification_years_as_printed'] = '2015 - Present'
    elif change == 'grant_period': proof['source_grant_period']['start'] = '2020-01-01'
    elif change == 'grant_title': proof['project_title'] = 'Another project'
    elif change == 'source_kind': entry['dated_role_observation']['kind'] = 'explicit_role_start'
    elif change == 'wrong_PI': entry.update(pi='Another Person', kind=D.KIND, stage2_review=True)
    elif change == 'wrong_kind': entry.update(pi=D.NAME, kind='own_group', stage2_review=True)
    elif change == 'unreviewed': entry.update(pi=D.NAME, kind=D.KIND, stage2_review=False)
    elif change == 'lab': entry['lab_units'] = ['new-lab']
    with pytest.raises(SystemExit):
        A.validate(key, entry, db)


@pytest.mark.parametrize('field', sorted(D.INTERVAL_FIELDS))
def test_rejects_all_employment_interval_exports(monkeypatch, field):
    entry, db = example(monkeypatch)
    entry[field] = '2022-05-15'
    with pytest.raises(SystemExit):
        A.validate('duke', entry, db)


def test_project_date_mode_requires_the_distinct_source_proof(monkeypatch):
    entry, _ = example(monkeypatch)
    entry.pop(A.PROOF)
    with pytest.raises(SystemExit, match='distinct named qualified research grant proof'):
        role_date(entry, original_texts=[D.QUOTE])

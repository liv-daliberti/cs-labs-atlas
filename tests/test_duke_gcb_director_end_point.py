"""Historical Duke research-team leadership must keep its exact qualified endpoint."""
import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C
import duke_gcb_director_end_point as D


def example(monkeypatch, change=None):
    change = change or {}
    public = dict(displayName=change.get('public_name', D.NAME),
                  names=dict(visibility=dict(visibility=change.get('public_visibility', 'PUBLIC')),
                             givenNames=dict(value='Hilmar'), familyName=dict(value='Lapp')),
                  biography=dict(visibility=dict(visibility='PUBLIC'),
                                 biography=dict(value=change.get('leadership', D.LEADERSHIP))))
    role = dict(source=change.get('source', D.ORCID), sourceName=D.NAME,
                visibility=dict(visibility=change.get('role_visibility', 'PUBLIC')),
                affiliationType=dict(value='employment'),
                affiliationName=dict(value=change.get('school', D.SCHOOL)),
                departmentName=dict(value=change.get('department', D.DEPARTMENT)),
                roleTitle=dict(value=change.get('role', D.ROLE)),
                startDate=copy.deepcopy(change.get('start', D.START)),
                endDate=copy.deepcopy(change.get('end', D.END)))
    employment = dict(affiliationGroups=dict(EMPLOYMENT=[{}, {}, {}, dict(defaultAffiliation=role)]))
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for constant, document in [('PUBLIC', public), ('EMP', employment)]:
        raw = json.dumps(document).encode()
        receipt = dict(getattr(D, constant), sha256=hashlib.sha256(raw).hexdigest())
        monkeypatch.setattr(D, constant, receipt)
        db.execute('insert into live values(?,?,?,?,?)',
                   (receipt['url'], 200, receipt['sha256'], zlib.compress(raw), receipt['observed']))
    proof = dict(format=D.FORMAT, source_name=D.NAME, owned_public_record=copy.deepcopy(D.PUBLIC),
                 employment_record_pointer=D.POINTER, leadership_quote=D.LEADERSHIP,
                 qualified_role=D.ROLE, scoped_research_team=D.DEPARTMENT, point=copy.deepcopy(D.POINT))
    entry = dict(name=D.NAME, unit='duke', **D.EMP, quote=D.ROLE, role=D.ROLE,
                 json_pointer=D.POINTER, ladder=False, appointment_rank='other',
                 unmapped_department_context_only=True,
                 source_role_observation_point=D.POINT['date'],
                 structured_role_observation=copy.deepcopy(D.STRUCTURED),
                 academic_research_responsibility=proof)
    return entry, db


def test_exact_past_team_role_is_only_the_source_employment_endpoint(monkeypatch, tmp_path):
    entry, db = example(monkeypatch)
    before = copy.deepcopy(entry)
    assert A.validate('duke', entry, db) == entry[A.PROOF]
    assert entry == before
    hand = C.hand_evidence('duke', db, entries=[entry])['hilmar lapp'][0]
    assert hand['ladder'] is False and hand['appointment_rank'] == 'other'
    assert C.faculty_observed(hand) == '20250930'
    assert hand['observed'] == D.EMP['observed']
    basis = dict(entry, pi=D.NAME, kind=D.KIND, stage2_review=True)
    assert C._group_role_match(hand, basis)
    path = tmp_path / 'pi-basis-evidence.json'
    path.write_text(json.dumps([basis]))
    monkeypatch.setattr(C.P, 'data', lambda *args: path)
    monkeypatch.setattr(C.W, 'con', lambda *args: db)
    assert C.reviewed_pi_basis('duke')['hilmar lapp'] == [basis]
    assert not any(k in hand for k in ('start', 'end', 'historical_appointment', 'periods'))


@pytest.mark.parametrize('with_basis', [True, False])
def test_native_review_needs_research_responsibility_and_uses_only2025(monkeypatch, tmp_path, with_basis):
    entry, db = example(monkeypatch)
    basis = dict(entry, pi=D.NAME, kind=D.KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/fixture/hilmar'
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
        assert row['rank'] == 'other' and row['is_pi']
        assert row['pi_basis']['source_role_observation_point'] == '2025-09-30'
        assert row['pi_basis']['observed'] == '20250930'
        assert row['pi_basis']['retrieved_at'] == D.EMP['observed']
        assert row['pi_basis']['kind'] == D.KIND
        assert not any(k in row['pi_basis'] for k in ('start', 'end', 'historical_appointment'))
    else:
        assert additions == []


@pytest.mark.parametrize('change', [
    {'public_name': 'Another Lapp'}, {'public_visibility': 'PRIVATE'},
    {'role_visibility': 'PRIVATE'}, {'source': 'APP-THIRDPARTY'},
    {'school': 'Neuromatch'}, {'school': 'Duke Kunshan University'},
    {'department': 'Corporate Information Technology'}, {'role': 'Professor'},
    {'start': dict(year='2026', month='01', day='01')},
    {'end': dict(year='2026', month='12', day='15')},
    {'end': dict(year='2025', month='09', day='29')},
    {'end': dict(year='2025', month='', day='')},
    {'leadership': 'I currently lead the Imageomics Institute.'},
    {'leadership': "I led the informatics team at another university's center."},
    {'leadership': D.LEADERSHIP.replace('I led', 'I joined')},
    {'leadership': D.LEADERSHIP + ' ' + D.LEADERSHIP},
])
def test_wrong_actor_host_qualification_time_or_current_group_never_substitutes(monkeypatch, change):
    entry, db = example(monkeypatch, change)
    with pytest.raises(SystemExit):
        A.validate('duke', entry, db)


@pytest.mark.parametrize(('field', 'value'), [
    ('name', 'Other Lapp'), ('unit', 'CS'), ('role', 'Professor'),
    ('quote', 'Principal Investigator'), ('ladder', True), ('appointment_rank', 'ladder'),
    ('source_role_observation_point', '2026-12-15'),
    ('source_role_observation_point', '2014-06-01'),
    ('json_pointer', '/affiliationGroups/EMPLOYMENT/0/defaultAffiliation'),
    ('sha256', '0' * 64), ('observed', '2025-09-30'),
    ('start', '2014-06-01'), ('end', '2025-09-30'), ('source_year', 2025),
    ('years_listed', [2014, 2025, 2026]), ('lab_units', ['Duke GCB']),
    ('dated_role_observation', dict(date='2025-09-30', precision='day', kind='institutional_snapshot')),
])
def test_source_point_never_becomes_ordinary_current_calendar_or_lab_ownership(monkeypatch, field, value):
    entry, db = example(monkeypatch)
    entry[field] = value
    with pytest.raises(SystemExit):
        A.validate('duke', entry, db)


@pytest.mark.parametrize('field', ['owned_public_record', 'employment_record_pointer', 'leadership_quote',
                                 'qualified_role', 'scoped_research_team', 'point'])
def test_proof_cannot_retarget_another_source_or_date(monkeypatch, field):
    entry, db = example(monkeypatch)
    entry[A.PROOF][field] = 'substitute'
    with pytest.raises(SystemExit):
        A.validate('duke', entry, db)


def test_qualified_basis_needs_the_same_reviewed_responsibility_kind(monkeypatch):
    entry, db = example(monkeypatch)
    basis = dict(entry, pi=D.NAME, kind='ladder_faculty', stage2_review=True)
    with pytest.raises(SystemExit):
        A.validate('duke', basis, db)
    assert not C._group_role_match(dict(entry, academic_research_responsibility=None),
                                   dict(entry, pi=D.NAME, kind=D.KIND, stage2_review=True))

"""Stage 7 does not reopen stage 6 (owner 2026-12-24): once stage 6 accepted a school's students, a lab-page audit rerun (stage 7
papers work) keeps the students section byte-for-byte, holds new student finds in a side file, and keeps an LP students
acceptance wired."""
import hashlib
import json

import pytest

import labpage_audit as L
import native_student_acceptance as N


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(L.P, 'data', lambda fn, school=None, root=None: tmp_path / fn)
    monkeypatch.setattr(L.P, 'data_w', lambda fn, school=None: tmp_path / fn)
    monkeypatch.setattr(L, 'Kit', lambda school: None)
    monkeypatch.setattr(L, 'school_summary', lambda *args: {})
    monkeypatch.setattr(L, 'onboarding', lambda school: True)
    monkeypatch.setattr(L, 'fix_titles_from_arxiv', lambda rows, **kwargs: None)
    monkeypatch.setattr(L, 'withhold_heading_conflict', lambda kit, school, row: row)
    monkeypatch.setattr(L, 'withhold_bio_degree_role', lambda row: row)
    monkeypatch.setattr(L, 'REFRESH_STUDENTS', False)
    return tmp_path


def student(name):
    return dict(pi='Professor Example', name=name, role='phd', years=[2025, 2025], alumni=False, url='https://example.edu/group',
                sha256='a' * 64, quote=f'{name} (PhD student)')


def paper(title):
    return dict(pi='Professor Example', title=title, year=2024, doi=None, key=title, url='https://example.edu/pubs', sha256='b' * 64,
                quote=title)


def write_prev(tmp, students, papers):
    raw = json.dumps(dict(school='test', generated_at='2026-12-01T00:00:00+00:00', students=students, papers=papers), indent=1).encode()
    (tmp / 'labpage-additions.json').write_bytes(raw)
    return raw


def test_open_school_regenerates_students(files):
    write_prev(files, [student('Old Member')], [])
    L.write_audit('test', [], [student('New Member')], [])
    out = json.loads((files / 'labpage-additions.json').read_text())
    assert [s['name'] for s in out['students']] == ['New Member']
    assert not (files / 'labpage-student-proposals-held.json').exists()


def test_lp_accepted_students_kept_and_still_wired(files):
    kept = [student('Accepted Member')]
    raw = write_prev(files, kept, [paper('Old paper')])
    acc = dict(school='test', additions_sha256=hashlib.sha256(raw).hexdigest(),
               students=dict(accepted=True, round=3), papers=dict(accepted=True, round=3))
    (files / 'labpage-acceptance.json').write_text(json.dumps(acc))
    assert L.students_closed('test') == 'lp'
    L.write_audit('test', [], [student('Accepted Member'), student('Found In Stage 7')], [paper('Old paper'), paper('New paper')])
    new_raw = (files / 'labpage-additions.json').read_bytes()
    out = json.loads(new_raw)
    assert out['students'] == kept
    held = json.loads((files / 'labpage-student-proposals-held.json').read_text())
    assert {s['name'] for s in held['students']} == {'Accepted Member', 'Found In Stage 7'}
    acc2 = json.loads((files / 'labpage-acceptance.json').read_text())
    # the build wires additions only when the acceptance names the file it reads: students stay accepted on the new file
    assert acc2['additions_sha256'] == hashlib.sha256(new_raw).hexdigest()
    assert acc2['students']['accepted'] is True
    # a papers kind with a new row needs its own (stage 7) round
    assert acc2['papers']['accepted'] is False


def test_refresh_students_flag_regenerates(files, monkeypatch):
    raw = write_prev(files, [student('Accepted Member')], [])
    (files / 'labpage-acceptance.json').write_text(json.dumps(dict(additions_sha256=hashlib.sha256(raw).hexdigest(),
                                                                   students=dict(accepted=True))))
    monkeypatch.setattr(L, 'REFRESH_STUDENTS', True)
    L.write_audit('test', [], [student('New Member')], [])
    assert [s['name'] for s in json.loads((files / 'labpage-additions.json').read_text())['students']] == ['New Member']


def test_native_accepted_school_keeps_empty_students(files, monkeypatch):
    # Cambridge: stage 6 closed by the native ledger with no LP additions at all; a stage 7 audit must not create LP students,
    # which would take gate 6 off the native path (no_lp_additions)
    ledger = files / 'native-student-acceptance.json'
    ledger.write_text('{}')
    monkeypatch.setattr(N, 'ledger_path', lambda school: ledger)
    monkeypatch.setattr(N, 'load', lambda school: dict(events=[]))
    monkeypatch.setattr(N, 'latest_judged', lambda doc: ({}, dict(accepted=True), None))
    assert L.students_closed('test') == 'native'
    L.write_audit('test', [], [student('Found In Stage 7')], [paper('A paper')])
    out = json.loads((files / 'labpage-additions.json').read_text())
    assert out['students'] == [] and len(out['papers']) == 1
    monkeypatch.setattr(N.P, 'data', lambda fn, school=None, root=None: files / fn)
    N.no_lp_additions('test')   # still passes: gate 6 stays on the native ledger
    held = json.loads((files / 'labpage-student-proposals-held.json').read_text())
    assert [s['name'] for s in held['students']] == ['Found In Stage 7']


def test_native_failed_judgment_is_not_closed(files, monkeypatch):
    ledger = files / 'native-student-acceptance.json'
    ledger.write_text('{}')
    monkeypatch.setattr(N, 'ledger_path', lambda school: ledger)
    monkeypatch.setattr(N, 'load', lambda school: dict(events=[]))
    monkeypatch.setattr(N, 'latest_judged', lambda doc: ({}, dict(accepted=False), None))
    assert L.students_closed('test') is None

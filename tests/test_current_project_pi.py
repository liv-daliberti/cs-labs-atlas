import hashlib
import json
import sqlite3
import zlib

import pytest

import current_project_pi as C


def fixture(monkeypatch, tmp_path, table=False):
    db = sqlite3.connect(':memory:')
    db.execute('create table live(url text,sha256 text,raw_zlib blob,status integer,fetched_at text,content_type text)')
    role_text = 'Dr Avery Scientist Research Assistant Professor'
    role_html = '<h1>Dr Avery Scientist</h1><p>Research Assistant Professor</p>'
    block = 'Project title: Autonomous navigation methods Funding programme: Research Fund Role: Principal Investigator'
    row = 'Autonomous navigation methods Dr Avery Scientist Research Assistant Professor $1000'
    project_html = ('<table><tr><th>Project title</th><th>PI</th><th>Funding</th></tr>'
                    '<tr><td>Autonomous navigation methods</td><td>Dr Avery Scientist Research Assistant Professor</td><td>$1000</td></tr></table>')
    def add(url, html):
        raw = html.encode(); sha = hashlib.sha256(raw).hexdigest()
        db.execute('insert into live values(?,?,?,?,?,?)', (url, sha, zlib.compress(raw), 200, '2026-12-13T10:00:00', 'text/html'))
        return sha
    url = 'https://example.edu/avery'
    role_sha = add(url, role_html + ('' if table else '<p>'+block+'</p>'))
    role = dict(url=url, sha256=role_sha, quote=role_text, observed='2026-12-13T10:00:00')
    project_url = 'https://example.edu/funding' if table else url
    project_sha = add(project_url, project_html) if table else role_sha
    proof = dict(format='institutional_pi_table' if table else 'own_profile_project', person_name_as_printed='Dr Avery Scientist')
    proof.update(dict(table_index=0, header_row_index=0, row_index=1, project_column=0, pi_column=1) if table else
                 dict(principal_investigator_quote='Role: Principal Investigator'))
    entry = dict(pi='Avery Scientist', unit='CS', role='Research Assistant Professor', appointment_rank='research',
                 kind='current_project_pi', stage2_review=True, project_identifier='Autonomous navigation methods',
                 current_project_evidence=proof, faculty_role_evidence=role, appointment_supported_years=[2026],
                 url=project_url, sha256=project_sha, quote=row if table else block, observed='2026-12-13T10:00:00')
    (tmp_path/'cs-related-hand.json').write_text(json.dumps([dict(name='Avery Scientist', unit='CS',
          appointment_rank='research', ladder=False, **role)]))
    monkeypatch.setattr(C.P, 'data', lambda name, key: tmp_path/name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    return entry, db


@pytest.mark.parametrize('table', [False, True])
def test_current_project_retains_only_separately_observed_faculty_point(monkeypatch, tmp_path, table):
    entry, _ = fixture(monkeypatch, tmp_path, table)
    result = C.validate('example', entry)
    assert result['appointment_supported_years'] == [2026]
    assert 'start' not in result and 'end' not in result and 'source_asserted_grant_period' not in result


def test_current_project_rejects_invented_grant_bounds(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path)
    entry['source_asserted_grant_period'] = {'start': '2025-01', 'end': '2026-12'}
    with pytest.raises(SystemExit, match='never grant or appointment bounds'):
        C.validate('example', entry)


def test_current_project_table_cannot_borrow_another_pi(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path, True)
    entry['current_project_evidence']['person_name_as_printed'] = 'Dr Other Scientist'
    with pytest.raises(SystemExit, match='absent from its current faculty role'):
        C.validate('example', entry)


def test_current_project_table_requires_pi_column(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path, True)
    entry['current_project_evidence']['pi_column'] = 2
    with pytest.raises(SystemExit, match='same original row'):
        C.validate('example', entry)


def test_current_project_cannot_backfill_faculty_year(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path)
    entry['appointment_supported_years'] = [2025, 2026]
    with pytest.raises(SystemExit, match='only its independently observed faculty year'):
        C.validate('example', entry)


def test_current_project_requires_separate_matching_role_review(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path)
    entry['unit'] = 'OTHER'
    with pytest.raises(SystemExit, match='matching separately reviewed faculty point'):
        C.validate('example', entry)


def test_current_project_observation_cannot_be_relabelled(monkeypatch, tmp_path):
    entry, _ = fixture(monkeypatch, tmp_path)
    entry['observed'] = '2025-12-13'
    with pytest.raises(SystemExit, match='actual source date'):
        C.validate('example', entry)

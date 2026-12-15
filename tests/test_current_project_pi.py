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


def decra_fixture(monkeypatch, tmp_path, sole=False):
    entry, db = fixture(monkeypatch, tmp_path)
    name, path = ('Chentao Yue', '/chentao.yue?nsh') if sole else ('Adam Poulsen', '/adam.poulsen?nsh')
    stamp = '2026-12-13T10:00:00'
    def save(url, html):
        raw = html.encode(); sha = hashlib.sha256(raw).hexdigest()
        db.execute('insert into live values(?,?,?,?,?,?)', (url, sha, zlib.compress(raw), 200, stamp, 'text/html'))
        return dict(url=url, sha256=sha, observed=stamp)
    project = 'ARC DECRA' if sole else 'Sex technology to support sexuality for people with physical disability'
    quote = ('ARC DECRA 2025–2027: I hold an Australian Research Council Discovery Early Career Researcher Award as Sole Investigator.'
             if sole else "Adam's ARC DECRA project, " + project + ', examines co-design and ethical technology.')
    role_quote = 'Dr ' + name + ' is an ARC DECRA Fellow at the University of Sydney.'
    personal_url = 'https://chentaoyue.github.io/'
    role = dict(save('https://profiles.sydney.edu.au' + path,
        '<h1>Dr ' + name + '</h1><p>' + role_quote + '</p>' +
        ('<a href="' + personal_url + '">Personal Webpage</a>' if sole else '<p>' + quote + '</p>')), quote=role_quote)
    directory = save('https://profiles.sydney.edu.au/groups/177743/experts?perPage=100',
        '<div id="person"><a href="' + path + '">Dr ' + name + '</a></div>')
    own = dict(format='official_named_profile_literal_directory_link_v1', directory=directory,
               card_selector='#person', name_selector='a', name_as_printed='Dr ' + name,
               literal_href=path, heading_selector='h1', heading_quote='Dr ' + name)
    if sole:
        project_source = save(personal_url, '<h1>Chentao Yue</h1><p>ARC DECRA Fellow The University of Sydney</p><p>' + quote + '</p>')
    else:
        project_source = {k: role[k] for k in ('url', 'sha256', 'observed')}
    proof = dict(format='official_linked_sole_investigator_award' if sole else 'official_profile_own_decra_project',
                 person_name_as_printed=name, official_role_ownership=own)
    if sole: proof['literal_profile_href'] = personal_url
    entry.update(pi=name, project_identifier=project, quote=quote, **project_source,
                 current_project_evidence=proof, faculty_role_evidence=role)
    (tmp_path/'cs-related-hand.json').write_text(json.dumps([dict(name=name, unit='CS',
        appointment_rank='research', ladder=False, **role)]))
    return entry, db


@pytest.mark.parametrize('sole', [False, True])
def test_official_decra_responsibility_is_one_current_qualified_point(monkeypatch, tmp_path, sole):
    entry, _ = decra_fixture(monkeypatch, tmp_path, sole)
    result = C.validate('sydney', entry)
    assert result['appointment_supported_years'] == [2026]
    assert 'source_asserted_grant_period' not in result and 'lab_units' not in result


@pytest.mark.parametrize('change', ['different_project', 'different_person', 'ordinary_rank', 'foreign_school', 'backfill'])
def test_official_decra_does_not_transfer_an_award_or_invent_role_dates(monkeypatch, tmp_path, change):
    entry, _ = decra_fixture(monkeypatch, tmp_path)
    key = 'sydney'
    if change == 'different_project': entry['project_identifier'] = 'Another project'
    elif change == 'different_person': entry['current_project_evidence']['person_name_as_printed'] = 'Someone Else'
    elif change == 'ordinary_rank': entry['appointment_rank'] = 'ladder'
    elif change == 'foreign_school': key = 'elsewhere'
    else: entry['appointment_supported_years'] = [2025, 2026]
    with pytest.raises(SystemExit): C.validate(key, entry)


def test_sole_investigator_requires_literal_official_link(monkeypatch, tmp_path):
    entry, _ = decra_fixture(monkeypatch, tmp_path, True)
    entry['current_project_evidence']['literal_profile_href'] = 'https://colleague.example/'
    with pytest.raises(SystemExit, match='literal official-to-personal link'):
        C.validate('sydney', entry)

import copy
import hashlib
import json
import re
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A


def witness(monkeypatch, kind='thesis'):
    monkeypatch.setattr(A.S, 'aff_rx', lambda key: re.compile(r'TU Darmstadt|Technical University of Darmstadt'))
    connection = sqlite3.connect(':memory:')
    connection.execute('create table live(url text,sha256 text,status integer,raw_zlib blob,fetched_at text)')
    name, oid, url = 'Jane Example', '0000-0000-0000-0001', 'https://example.org/jane/'

    def save(address, content):
        raw = content.encode() if isinstance(content, str) else json.dumps(content).encode()
        receipt = dict(url=address, sha256=hashlib.sha256(raw).hexdigest(), observed='2026-12-14T12:00:00')
        connection.execute('insert into live values(?,?,?,?,?)',
                           (address, receipt['sha256'], 200, zlib.compress(raw), receipt['observed']))
        return receipt

    public = dict(displayName=name, website=dict(websites=[dict(source=oid, sourceName=name,
                  visibility=dict(visibility='PUBLIC'), url=dict(value=url))]))
    own = dict(format='orcid_self_public_literal_site_v1', source_orcid=oid, source_name=name,
               public_record=save('https://orcid.org/' + oid + '/public-record.json', public), website_index=0, links=[])
    proof = dict(format=A.THESIS, ownership=own,
                 point=dict(date='2022-09-26', date_quote='2022/09/26', precision='day', kind='explicit_research_supervision_record'),
                 context_selector='body', context_quote='Supervised Theses', heading_selector='h2',
                 heading_quote='Supervised Theses', academic_role=None, thesis=None, group=None)
    role = 'postdoctoral researcher'
    if kind == 'thesis':
        sentence = 'Since June 2020, I am a postdoctoral researcher at TU Darmstadt.'
        html = '<body><p>' + sentence + '</p><h2>Supervised Theses</h2><ul><li>2022/09/26 Master Thesis: Efficient runtime type checking of MPI applications</li></ul></body>'
        main = save(url, html)
        proof['academic_role'] = dict(format='same_owned_html_academic_role', source=main, record_pointer=None,
                                     qualification_start_observation='2020-06', role_quote=role,
                                     qualification_end_observation=None,
                                     school_quote='TU Darmstadt', context_selector='p', context_quote=sentence)
        proof['thesis'] = dict(selector='li', title='Efficient runtime type checking of MPI applications',
                               degree_quote='Master Thesis', degree_heading_selector=None,
                               school_quote=None, student_institution_status='unasserted')
        rank, entry_kind, quote = 'research', A.THESIS_KIND, 'Supervised Theses'
    elif kind == 'group':
        role = 'Postdoctoral Researcher & Head of HCI group'
        context = role + ' Jan. 2019 – Apr. 2022 TU Darmstadt'
        html = '<body><section id="career"><h4>' + role + '</h4><h5>Jan. 2019 – Apr. 2022</h5><p>TU Darmstadt</p><h4>Professor at Elsewhere University</h4><h5>May 2022 – Dec. 2025</h5></section></body>'
        main = save(url, html)
        proof.update(format=A.GROUP, point=dict(date='2022-04', date_quote='Apr. 2022', precision='month', kind='explicit_role_end'),
                     context_selector='#career', context_quote=context, heading_selector=None, heading_quote=None,
                     group=dict(role_quote=role, group_quote='HCI group', school_quote='TU Darmstadt', record_heading=role))
        rank, entry_kind, quote = 'research', A.GROUP_KIND, role
    else:
        role = 'research group leader'
        sentence = name + ' is a research group leader at Secure Mobile Networking Lab at TU Darmstadt.'
        main = save(url, '<body><p>' + sentence + '</p><p>Former visitor at Elsewhere University in 2018.</p></body>')
        proof.update(format=A.GROUP, point=dict(date='2026', date_quote=None, precision='year', kind='observed_current_role'),
                     context_selector='p:first-of-type', context_quote=sentence, heading_selector=None, heading_quote=None,
                     group=dict(role_quote=role, group_quote='Secure Mobile Networking Lab', school_quote='TU Darmstadt', record_heading=None))
        rank, entry_kind, quote = 'other', A.GROUP_KIND, sentence
    entry = dict(name=name, pi=name, unit='tudarmstadt', role=role, appointment_rank=rank, ladder=False,
                 kind=entry_kind, stage2_review=True, quote=quote, **main,
                 source_role_observation_point=proof['point']['date'], source_year=None, years_listed=[],
                 academic_research_responsibility=proof)
    return entry, connection, save, public


@pytest.mark.parametrize('kind', ['thesis', 'group', 'current'])
def test_qualified_research_responsibility_retains_rank_point_and_unknown_student_institution(monkeypatch, kind):
    entry, connection, _, _ = witness(monkeypatch, kind)
    before = copy.deepcopy(entry)
    result = A.validate('tudarmstadt', entry, connection)
    assert result == entry[A.PROOF]
    assert entry == before
    assert entry['appointment_rank'] == ('other' if kind == 'current' else 'research')
    if kind == 'thesis':
        assert result['thesis']['student_institution_status'] == 'unasserted'
        assert result['thesis']['school_quote'] is None


def official_program_witness(monkeypatch):
    entry, connection, save, _ = witness(monkeypatch, 'current')
    monkeypatch.setattr(A.S, 'aff_rx', lambda key: re.compile(r'University of Sydney'))
    name, path = 'Andrew Hill', '/andrew.hill?nsh'
    directory = save('https://profiles.sydney.edu.au/groups/177675/experts?perPage=100',
                     '<div id="andrew"><a class="name" href="' + path + '">Dr Andrew Hill</a></div>')
    sentence = ('Dr Andrew Hill is Program Lead of the Rio Tinto Sydney Innovation Hub in the Faculty of Engineering '
                'at the University of Sydney, where he leads multidisciplinary research programs spanning robotics and sensing.')
    receipt = save('https://profiles.sydney.edu.au' + path,
                   '<h1>Dr Andrew Hill</h1><p id="bio">' + sentence + '</p>')
    proof = entry[A.PROOF]
    proof.update(ownership=dict(format='official_named_profile_literal_directory_link_v1', directory=directory,
                                card_selector='#andrew', name_selector='a.name', name_as_printed='Dr Andrew Hill',
                                literal_href=path, heading_selector='h1', heading_quote='Dr Andrew Hill'),
                 context_selector='#bio', context_quote=sentence,
                 group=dict(role_quote='Program Lead', group_quote='Rio Tinto Sydney Innovation Hub',
                            school_quote='University of Sydney', record_heading=None))
    entry.update(name=name, pi=name, unit='sydney', role='Program Lead', quote=sentence, **receipt)
    return entry, connection, save


def test_official_named_research_program_keeps_rank_and_current_point_without_own_lab_claim(monkeypatch):
    entry, connection, _ = official_program_witness(monkeypatch)
    before = copy.deepcopy(entry)
    assert A.validate('sydney', entry, connection) == entry[A.PROOF]
    assert entry == before
    assert entry['appointment_rank'] == 'other'
    assert entry['source_role_observation_point'] == '2026' and entry['years_listed'] == []


@pytest.mark.parametrize('change', ['colleague', 'foreign_origin', 'wrong_heading', 'administrative_program',
                                    'rank', 'past_point', 'school'])
def test_official_program_rejects_transferred_identity_or_unqualified_leadership(monkeypatch, change):
    entry, connection, save = official_program_witness(monkeypatch)
    own = entry[A.PROOF]['ownership']
    if change == 'colleague':
        own['directory'] = save(own['directory']['url'],
            '<div id="andrew"><a class="name" href="/andrew.hill?nsh">Dr Someone Else</a></div>')
    elif change == 'foreign_origin':
        entry['url'] = 'https://elsewhere.example/andrew.hill?nsh'
    elif change == 'wrong_heading':
        entry.update(save(entry['url'], '<h1>Dr Someone Else</h1><p id="bio">' + entry['quote'] + '</p>'))
    elif change == 'administrative_program':
        entry[A.PROOF]['group']['group_quote'] = 'administrative services hub'
    elif change == 'rank':
        entry['appointment_rank'] = 'ladder'
    elif change == 'past_point':
        entry[A.PROOF]['point']['date'] = '2020'
    else:
        entry[A.PROOF]['group']['school_quote'] = 'Elsewhere University'
    with pytest.raises(SystemExit):
        A.validate('sydney', entry, connection)


@pytest.mark.parametrize('field,value', [('ladder', True), ('unit', 'elsewhere'), ('source_year', 2022),
                                       ('years_listed', [2022]), ('pi', 'Different Person'),
                                       ('appointment_rank', 'professor'), ('stage2_review', False),
                                       ('kind', 'own_group'), ('start', 2020), ('end', 2026),
                                       ('source_role_observation_point', '2022')])
def test_rejects_invented_rank_period_subject_or_responsibility(monkeypatch, field, value):
    entry, connection, _, _ = witness(monkeypatch)
    entry[field] = value
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('field,value', [('source', '0000-0000-0000-0002'), ('sourceName', 'Another Person'),
                                       ('visibility', {'visibility': 'PRIVATE'}), ('url', {'value': 'https://elsewhere.example/'})])
def test_website_must_be_same_person_public_self_assertion(monkeypatch, field, value):
    entry, connection, save, public = witness(monkeypatch)
    public['website']['websites'][0][field] = value
    own = entry[A.PROOF]['ownership']
    own['public_record'] = save(own['public_record']['url'], public)
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


def test_own_page_outbound_colleague_link_does_not_transfer_ownership(monkeypatch):
    entry, connection, save, _ = witness(monkeypatch)
    root = entry['url']
    colleague = 'https://colleague.example/own-research/'
    origin = save(root, '<a href="' + colleague + '">Research colleague</a>')
    own = entry[A.PROOF]['ownership']
    own['links'] = [dict(source=origin, literal_href=colleague, target_url=colleague)]
    entry['url'] = colleague
    with pytest.raises(SystemExit, match='same origin'):
        A.ownership(entry, connection, own)


def test_original_bytes_and_retrieval_receipt_are_verified(monkeypatch):
    entry, connection, _, _ = witness(monkeypatch)
    connection.execute('update live set raw_zlib=? where url=?', (zlib.compress(b'changed source'), entry['url']))
    with pytest.raises(SystemExit, match='different hash'):
        A.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('field,value', [('date', '2019-09-26'), ('date', '2022'), ('date_quote', '2022'),
                                       ('precision', 'year'), ('date', '2022-02-31'), ('date', '2027-09-26')])
def test_supervision_point_preserves_literal_date_precision_and_qualified_role_start(monkeypatch, field, value):
    entry, connection, _, _ = witness(monkeypatch)
    entry[A.PROOF]['point'][field] = value
    entry['source_role_observation_point'] = entry[A.PROOF]['point']['date']
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('field,value', [('title', 'An invented research thesis title'), ('degree_quote', 'Course project'),
                                       ('school_quote', 'Elsewhere University'), ('student_institution_status', 'TU Darmstadt'),
                                       ('selector', 'p')])
def test_research_title_degree_and_source_item_must_match_without_student_enrollment_inference(monkeypatch, field, value):
    entry, connection, _, _ = witness(monkeypatch)
    entry[A.PROOF]['thesis'][field] = value
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


def test_adjacent_foreign_job_date_cannot_date_research_group_role(monkeypatch):
    entry, connection, _, _ = witness(monkeypatch, 'group')
    point = entry[A.PROOF]['point']
    point.update(date='2025-12', date_quote='Dec. 2025')
    entry['source_role_observation_point'] = '2025-12'
    with pytest.raises(SystemExit, match='selected original role endpoint'):
        A.validate('tudarmstadt', entry, connection)


def test_historical_group_cannot_drop_record_heading_and_borrow_an_adjacent_foreign_date(monkeypatch):
    entry, connection, _, _ = witness(monkeypatch, 'group')
    proof = entry[A.PROOF]
    proof['group']['record_heading'] = None
    proof['context_quote'] += ' Professor at Elsewhere University May 2022 – Dec. 2025'
    proof['point'].update(date='2025-12', date_quote='Dec. 2025')
    entry['source_role_observation_point'] = '2025-12'
    with pytest.raises(SystemExit, match='bounded original role-record heading'):
        A.validate('tudarmstadt', entry, connection)


def test_current_role_point_does_not_reuse_an_old_qualification_year(monkeypatch):
    entry, connection, _, _ = witness(monkeypatch, 'current')
    entry[A.PROOF]['point']['date'] = '2018'
    entry['source_role_observation_point'] = '2018'
    with pytest.raises(SystemExit, match='observation year'):
        A.validate('tudarmstadt', entry, connection)


def test_unrelated_or_administrative_group_leadership_is_not_academic_research_responsibility(monkeypatch):
    entry, connection, _, _ = witness(monkeypatch, 'current')
    entry[A.PROOF]['group']['group_quote'] = 'Administration Group'
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


def test_thesis_before_supervision_heading_is_not_owned_advising_evidence(monkeypatch):
    entry, connection, save, _ = witness(monkeypatch)
    html = '<body><p>Since June 2020, I am a postdoctoral researcher at TU Darmstadt.</p><ul><li>2022/09/26 Master Thesis: Efficient runtime type checking of MPI applications</li></ul><h2>Supervised Theses</h2></body>'
    main = save(entry['url'], html)
    entry.update(main)
    entry[A.PROOF]['academic_role']['source'] = main
    with pytest.raises(SystemExit, match='follow its own supervision heading'):
        A.validate('tudarmstadt', entry, connection)


def self_role_witness(monkeypatch, end='2023'):
    entry, connection, save, _ = witness(monkeypatch)
    own = entry[A.PROOF]['ownership']
    record = dict(source=own['source_orcid'], sourceName=entry['name'], visibility=dict(visibility='PUBLIC'),
                  affiliationType=dict(value='employment'), affiliationName=dict(value='TU Darmstadt'),
                  roleTitle=dict(value=entry['role']), startDate=dict(year='2020', month='06', day=''),
                  endDate=dict(year=end, month='12', day=''))
    source = save('https://orcid.org/' + own['source_orcid'] + '/affiliationGroups.json',
                  dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)])))
    entry[A.PROOF]['academic_role'] = dict(format='own_public_self_employment_qualification', source=source,
        record_pointer='/affiliationGroups/EMPLOYMENT/0/defaultAffiliation', qualification_start_observation='2020-06',
        qualification_end_observation=end + '-12', role_quote=entry['role'], school_quote='TU Darmstadt',
        context_selector=None, context_quote=None)
    return entry, connection, save, record


def test_self_entered_qualification_preserves_both_original_endpoints_without_exporting_a_period(monkeypatch):
    entry, connection, _, _ = self_role_witness(monkeypatch)
    result = A.validate('tudarmstadt', entry, connection)
    assert result['academic_role']['qualification_start_observation'] == '2020-06'
    assert result['academic_role']['qualification_end_observation'] == '2023-12'
    assert not any(field in entry for field in A.INTERVAL_FIELDS)


def test_supervision_after_known_role_end_is_rejected(monkeypatch):
    entry, connection, _, _ = self_role_witness(monkeypatch, end='2021')
    with pytest.raises(SystemExit, match='follow the actual explicit qualified-role end'):
        A.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('field,value', [('qualification_end_observation', None), ('qualification_start_observation', None),
                                       ('record_pointer', '/affiliationGroups/EMPLOYMENT/1/defaultAffiliation')])
def test_self_role_cannot_drop_dates_or_use_an_unrelated_record(monkeypatch, field, value):
    entry, connection, _, _ = self_role_witness(monkeypatch)
    entry[A.PROOF]['academic_role'][field] = value
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


@pytest.mark.parametrize('field,value', [('source', '0000-0000-0000-0002'), ('sourceName', 'Another Person'),
                                       ('visibility', {'visibility': 'PRIVATE'}), ('affiliationType', {'value': 'education'}),
                                       ('affiliationName', {'value': 'Elsewhere University'}), ('roleTitle', {'value': 'Doctoral student'})])
def test_research_qualification_must_be_same_person_public_school_employment(monkeypatch, field, value):
    entry, connection, save, record = self_role_witness(monkeypatch)
    record[field] = value
    role = entry[A.PROOF]['academic_role']
    role['source'] = save(role['source']['url'], dict(affiliationGroups=dict(EMPLOYMENT=[dict(defaultAffiliation=record)])))
    with pytest.raises(SystemExit):
        A.validate('tudarmstadt', entry, connection)


def heading_degree_witness(monkeypatch):
    entry, connection, save, _ = witness(monkeypatch)
    html = '<body><p>Since June 2020, I am a postdoctoral researcher at TU Darmstadt.</p><h2>Supervised Theses</h2><h3 id="degree">Bachelor theses</h3><table><tr><td>09/2022</td><td>Efficient runtime type checking of MPI applications</td></tr></table></body>'
    main = save(entry['url'], html)
    entry.update(main)
    entry[A.PROOF]['academic_role']['source'] = main
    entry[A.PROOF]['thesis'].update(selector='tr', degree_quote='Bachelor theses', degree_heading_selector='#degree')
    entry[A.PROOF]['point'].update(date='2022-09', date_quote='09/2022', precision='month')
    entry['source_role_observation_point'] = '2022-09'
    return entry, connection, save, html


def test_degree_heading_can_qualify_its_own_immediately_following_thesis_item(monkeypatch):
    entry, connection, _, _ = heading_degree_witness(monkeypatch)
    assert A.validate('tudarmstadt', entry, connection)['thesis']['degree_quote'] == 'Bachelor theses'


def test_degree_heading_cannot_be_borrowed_across_a_different_section(monkeypatch):
    entry, connection, save, html = heading_degree_witness(monkeypatch)
    main = save(entry['url'], html.replace('<table>', '<h3>Course exercises</h3><table>'))
    entry.update(main)
    entry[A.PROOF]['academic_role']['source'] = main
    with pytest.raises(SystemExit, match='same original thesis item'):
        A.validate('tudarmstadt', entry, connection)

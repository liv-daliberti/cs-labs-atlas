import copy
import hashlib
import json
import sqlite3
import zlib

import pytest

import academic_research_responsibility as A
import cs_related_school as C


def example(monkeypatch):
    oid = '0000-0002-0084-433X'
    public = dict(displayName='Changde Du', names=dict(visibility=dict(visibility='PUBLIC'),
        givenNames=dict(value='Changde'), familyName=dict(value='Du')),
        website=dict(websites=[dict(source=oid, sourceName='Changde Du',
            visibility=dict(visibility='PUBLIC'), url=dict(value='https://changdedu.github.io/'))]))
    body = ('<h3 class="author__name">Changde Du (杜长德)</h3><div class="page__inner-wrap">'
            '<header><h1 class="page__title">About me</h1></header><section class="page__content">'
            '<p>' + A.HTML_FUNDING_ROLE_QUOTE + '从事人工智能、NeuroAI领域的研究。'
            + A.HTML_FUNDING_QUOTE + '</p></section></div>')
    db = sqlite3.connect(':memory:')
    db.execute('create table captures(sha256 text,text text)')
    db.execute('create table live(url text,status integer,sha256 text,raw_zlib blob,fetched_at text)')
    for url, raw, at, constant in [
        ('https://changdedu.github.io/', body.encode(), '2026-12-15T08:21:52', 'HTML_FUNDING_SHA'),
        (f'https://orcid.org/{oid}/public-record.json', json.dumps(public).encode(),
         '2026-12-15T08:21:48', 'HTML_FUNDING_PUBLIC_SHA')]:
        digest = hashlib.sha256(raw).hexdigest()
        monkeypatch.setattr(A, constant, digest)
        db.execute('insert into live values(?,?,?,?,?)', (url, 200, digest, zlib.compress(raw), at))
    entry = dict(name='Changde Du', unit='CASIA', role='副研究员', quote=A.HTML_FUNDING_ROLE_QUOTE,
        url='https://changdedu.github.io/', sha256=A.HTML_FUNDING_SHA, observed='2026-12-15T08:21:52',
        ladder=False, appointment_rank='research', source_role_observation_point='2026',
        academic_research_responsibility=dict(format=A.HTML_FUNDING, source_name='Changde Du',
            ownership=dict(format='orcid_self_public_literal_site_v1', source_orcid=oid,
                source_name='Changde Du', public_record=dict(url=f'https://orcid.org/{oid}/public-record.json',
                    sha256=A.HTML_FUNDING_PUBLIC_SHA, observed='2026-12-15T08:21:48'), website_index=0, links=[]),
            heading_selector='h3.author__name', heading_quote='Changde Du (杜长德)',
            context_selector='section.page__content > p:first-of-type', role_quote=A.HTML_FUNDING_ROLE_QUOTE,
            funding_quote=A.HTML_FUNDING_QUOTE,
            point=dict(date='2026', date_quote=None, precision='year', kind='observed_current_role')))
    return entry, public, body, db


def test_personal_HTML_hosting_retains_qualified_role_and_no_grant_count(monkeypatch):
    entry, _, _, db = example(monkeypatch)
    before = copy.deepcopy(entry)
    assert A.validate('cas', entry, db) == entry[A.PROOF]
    assert entry == before
    checked = C.hand_evidence('cas', db, entries=[entry])['changde du'][0]
    assert checked['appointment_rank'] == 'research' and checked['ladder'] is False
    assert checked[A.PROOF] == entry[A.PROOF]
    assert checked['source_role_observation_point'] == '2026'
    basis = dict(entry, pi='Changde Du', kind=A.FUNDING_KIND, stage2_review=True)
    assert C._group_role_match(checked, basis)
    assert not any(k in checked[A.PROOF] for k in ('funding_count', 'project_identifier', 'grant_start', 'grant_end'))


@pytest.mark.parametrize('change', ['actor', 'partial', 'account', 'school', 'unit', 'ordinary',
    'title', 'quote', 'role_quote', 'funding_quote', 'heading', 'context', 'year', 'past', 'day',
    'date_quote', 'different_PI', 'own_group', 'unreviewed', 'public_receipt', 'website', 'child', 'unknown_format'])
def test_no_actor_role_kind_ownership_or_time_borrowing(monkeypatch, change):
    entry, _, _, db = example(monkeypatch)
    proof = entry[A.PROOF]
    key = 'cas'
    if change == 'actor': entry['name'] = proof['source_name'] = 'Changying Du'
    elif change == 'partial': entry['name'] = proof['source_name'] = 'Changde'
    elif change == 'account': proof['ownership']['source_orcid'] = '0000-0001-1111-1111'
    elif change == 'school': key = 'hust'
    elif change == 'unit': entry['unit'] = 'ICT'
    elif change == 'ordinary': entry.update(ladder=True, appointment_rank='ladder')
    elif change == 'title': entry['role'] = 'Associate Professor'
    elif change == 'quote': entry['quote'] = '北京中关村学院兼职导师'
    elif change == 'role_quote': proof['role_quote'] = '中国科学院自动化研究所研究员'
    elif change == 'funding_quote': proof['funding_quote'] = 'Changde Du is sole PI.'
    elif change == 'heading': proof['heading_quote'] = 'Huiguang He'
    elif change == 'context': proof['context_selector'] = 'body'
    elif change == 'year': entry['source_role_observation_point'] = proof['point']['date'] = '2025'
    elif change == 'past': proof['point']['kind'] = 'explicit_role_start'
    elif change == 'day': proof['point']['date'] = '2026-12-15'; proof['point']['precision'] = 'day'
    elif change == 'date_quote': proof['point']['date_quote'] = '2026'
    elif change == 'different_PI': entry.update(pi='Another Person', kind=A.FUNDING_KIND, stage2_review=True)
    elif change == 'own_group': entry.update(pi='Changde Du', kind='own_group', stage2_review=True)
    elif change == 'unreviewed': entry.update(pi='Changde Du', kind=A.FUNDING_KIND, stage2_review=False)
    elif change == 'public_receipt': proof['ownership']['public_record']['observed'] = '2026-12-14T08:21:48'
    elif change == 'website': proof['ownership']['website_index'] = 9
    elif change == 'child': proof['ownership']['links'] = [dict()]
    else: proof['format'] = A.FUNDING
    with pytest.raises(SystemExit): A.validate(key, entry, db)


@pytest.mark.parametrize('field', ['project_identifier', 'source_asserted_grant_period', 'grant_start', 'grant_end',
    'appointment_overlap_supported_years', 'json_pointer', 'structured_role_observation', 'dated_role_observation',
    'research_group_leadership', 'periods', 'start', 'end', 'faculty_periods'])
def test_no_project_or_appointment_calendar(monkeypatch, field):
    entry, _, _, db = example(monkeypatch)
    entry[field] = None
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('field', ['funding_count', 'funders', 'project_identifier', 'sole_PI', 'academic_role'])
def test_no_invented_funding_metadata(monkeypatch, field):
    entry, _, _, db = example(monkeypatch)
    entry[A.PROOF][field] = 2
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['other_heading', 'missing_role', 'collective', 'past', 'outside_paragraph',
    'outside_Aboutme', 'duplicated_heading', 'duplicated_biography'])
def test_actual_bounded_personal_biography_is_required_even_with_valid_new_hash(monkeypatch, change):
    entry, _, body, db = example(monkeypatch)
    if change == 'other_heading': body = body.replace('Changde Du (杜长德)', 'Changying Du')
    elif change == 'missing_role': body = body.replace(A.HTML_FUNDING_ROLE_QUOTE, '')
    elif change == 'collective': body = body.replace(A.HTML_FUNDING_QUOTE, '本实验室' + A.HTML_FUNDING_QUOTE)
    elif change == 'past': body = body.replace(A.HTML_FUNDING_QUOTE, '曾' + A.HTML_FUNDING_QUOTE)
    elif change == 'outside_paragraph': body = body.replace(A.HTML_FUNDING_QUOTE, '') + '<p>' + A.HTML_FUNDING_QUOTE + '</p>'
    elif change == 'outside_Aboutme': body = body.replace('About me', 'References')
    elif change == 'duplicated_heading': body += '<h3 class="author__name">Changde Du (杜长德)</h3>'
    else: body += '<section class="page__content"><p>' + A.HTML_FUNDING_ROLE_QUOTE + A.HTML_FUNDING_QUOTE + '</p></section>'
    raw = body.encode()
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'HTML_FUNDING_SHA', digest)
    entry['sha256'] = digest
    db.execute('update live set sha256=?,raw_zlib=? where url=?', (digest, zlib.compress(raw), entry['url']))
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('change', ['private', 'different_given_name', 'different_family_name', 'other_source', 'other_URL'])
def test_original_named_self_PUBLIC_site_binding_is_required(monkeypatch, change):
    entry, public, _, db = example(monkeypatch)
    if change == 'private': public['names']['visibility']['visibility'] = 'PRIVATE'
    elif change == 'different_given_name': public['names']['givenNames']['value'] = 'Changying'
    elif change == 'different_family_name': public['names']['familyName']['value'] = 'Wang'
    elif change == 'other_source': public['website']['websites'][0]['source'] = '0000-0001-1111-1111'
    else: public['website']['websites'][0]['url']['value'] = 'https://example.org/'
    raw = json.dumps(public).encode()
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(A, 'HTML_FUNDING_PUBLIC_SHA', digest)
    entry[A.PROOF]['ownership']['public_record']['sha256'] = digest
    db.execute('update live set sha256=?,raw_zlib=? where url=?', (digest, zlib.compress(raw),
        entry[A.PROOF]['ownership']['public_record']['url']))
    with pytest.raises(SystemExit): A.validate('cas', entry, db)


@pytest.mark.parametrize('with_basis', [True, False])
def test_actual_review_projection_requires_proof_and_keeps_full_qualified_basis(tmp_path, monkeypatch, with_basis):
    entry, _, _, db = example(monkeypatch)
    basis = dict(entry, pi='Changde Du', kind=A.FUNDING_KIND, stage2_review=True)
    pid = 'https://dblp.org/pid/178/4485'
    files = {'cs-related-candidates.json': [dict(name='Changde Du', aliases=[], source='dblp_affiliation', dblp=pid)],
        'dblp-affiliated.json': dict(persons=[dict(pid=pid, n_window=75,
            affiliations=[dict(text='Institute of Automation, Chinese Academy of Sciences')])]),
        'census-faculty.json': dict(faculty=[]), 'cs-related-hand.json': [entry],
        'pi-basis-evidence.json': [basis] if with_basis else []}
    for name, value in files.items(): (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(C, 'units_current', lambda key: True)
    monkeypatch.setattr(C, 'unit_pages', lambda key: [])
    monkeypatch.setattr(C.CO, 'section', lambda key: {})
    monkeypatch.setattr(C, 'oa_stats', lambda key: None)
    C.review('cas')
    decision = json.loads((tmp_path / 'cs-related-review.json').read_text())['decisions'][0]
    additions = json.loads((tmp_path / 'census-additions.json').read_text())
    assert decision['decision'] == ('accepted' if with_basis else 'research_or_other_rank')
    if not with_basis:
        assert additions == []
        return
    card = additions[0]
    assert card['rank'] == 'research' and card['is_pi']
    assert card['pi_basis']['kind'] == A.FUNDING_KIND
    assert card['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert card['pi_basis']['source_role_observation_point'] == '2026'
    assert card['years_listed'] == [2026] and card['lab_units'] == []
    assert not any(k in card['pi_basis'] for k in ('project_identifier', 'source_asserted_grant_period',
        'historical_appointment', 'grant_start', 'grant_end', 'employment_start', 'employment_end'))


def test_native_census_retains_HTML_hosting_proof_and_current_point(tmp_path, monkeypatch):
    import census_build as B
    entry, _, _, db = example(monkeypatch)
    basis = dict(entry, pi='Changde Du', kind=A.FUNDING_KIND, stage2_review=True)
    monkeypatch.setattr(C.P, 'data', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.P, 'data_w', lambda name, key=None: tmp_path / name)
    monkeypatch.setattr(C.W, 'con', lambda key: db)
    monkeypatch.setattr(B, 'reviewed_profile_names', lambda key, rows: rows)
    row = dict(name='Changde Du', observed='20261215000000', year=2026, half='H2', dept='CASIA', rank='research',
        titles=['副研究员'], dept_title=['副研究员'], kind='main', slot='research', homepage=None,
        profile=entry['url'], capture_url='https://example.org/roster', sha256='a' * 64, quote=entry['quote'])
    for name, value in [('rows.json', [row]), ('cs-related-hand.json', [entry]), ('pi-basis-evidence.json', [basis])]:
        (tmp_path / name).write_text(json.dumps(value))
    B.main('cas')
    person = json.loads((tmp_path / 'census-faculty.json').read_text())['faculty'][0]
    assert person['rank'] == 'research' and person['is_pi']
    assert person['pi_basis'][A.PROOF] == entry[A.PROOF]
    assert person['pi_basis']['source_role_observation_point'] == '2026'
    assert not any(k in person['pi_basis'] for k in ('project_identifier', 'source_asserted_grant_period',
        'historical_appointment', 'grant_start', 'grant_end', 'employment_start', 'employment_end'))
    assert not (tmp_path / 'census-overrides-school.json').exists()


@pytest.mark.parametrize('change', ['raw', 'receipt', 'status', 'missing'])
def test_actual_retained_originals_and_receipts_are_required(monkeypatch, change):
    entry, _, _, db = example(monkeypatch)
    if change == 'raw': db.execute('update live set raw_zlib=?', (zlib.compress(b'<p>Changed</p>'),))
    elif change == 'receipt': db.execute("update live set fetched_at='2026-12-14T08:21:52'")
    elif change == 'status': db.execute('update live set status=403')
    else: db.execute('delete from live')
    with pytest.raises(SystemExit): A.validate('cas', entry, db)

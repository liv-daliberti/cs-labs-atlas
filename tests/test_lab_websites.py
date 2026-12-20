"""Coverage must not silently turn unsearched PIs or moved sites into successes."""
import gzip
import json
import pytest

import lab_websites as W


@pytest.mark.parametrize('path, expected', [
    ('/person/', 'lab_site'),
    ('/PERSON/', 'lab_site'),
    ('/person/index.html', 'lab_site'),
    ('/persons/', 'lab_site'),
    ('/persons/index.htm', 'lab_site'),
    ('/person/ada/', 'pi_homepage'),
    ('/persons/ada', 'pi_homepage'),
    ('/person/ada/people/', 'pi_homepage'),
])
def test_team_directory_root_is_not_an_individual_person_page(path, expected):
    """STEP's actual /person/ endpoint is its whole team, including its director."""
    url = 'https://education.mit.edu' + path
    assert W.site_kind(url, 'Our Team', domains=('mit.edu',), lists_members=True) == expected
    review = dict(url=url, note='group heading: Our Team; lists members: True')
    assert W.reviewed_site_kind(review, domains=('mit.edu',)) == expected


@pytest.mark.parametrize('destination', ['https://expired.example/', 'https://other-university.edu/ada'])
def test_redirect_without_school_tie_cannot_assert_pi_departure(tmp_path, monkeypatch, destination):
    import hashlib
    import sqlite3
    import zlib
    db = tmp_path / 'captures.sqlite'
    body = b'<h1>Ada Example</h1><p>Research retrospective</p>'
    digest = hashlib.sha256(body).hexdigest()
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text, sha256 text, fetched_at text, status int, content blob)')
        con.execute('insert into captures values (?,?,?,?,?)', ('https://school.edu/ada', digest, '2026-11-29', 200, zlib.compress(body)))
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W, 'school_domains', lambda school: ['school.edu'])
    monkeypatch.setattr(W.P, 'data', lambda name, school=None: tmp_path / name)
    row = dict(pi='Ada Example', coverage='website', url='https://school.edu/ada', sha256=digest,
               reason_code='pi_homepage_only_no_lab_site', checks=[dict(source='candidate_site',
               url='https://school.edu/ada', final_url=destination, result='ok', sha256=digest)])
    out = W.verify_websites('unknown-fixture', {'labs': [row]})['labs'][0]
    assert out['coverage'] == 'pending'
    assert out['reason_code'] != 'pi_left_school_site_moved'
    assert out['url'] == 'https://school.edu/ada' and out['sha256'] == digest
    assert 'redirect_destination_needs_source_review' in out['evidence_gaps']


def test_www_https_redirect_does_not_infer_another_institution(tmp_path, monkeypatch):
    import hashlib
    import sqlite3
    import zlib
    url = 'http://www.lab.example/'
    body = b'<h1>Ada Example Research Laboratory</h1>'
    digest = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text, sha256 text, fetched_at text, status int, content blob)')
        con.execute('insert into captures values (?,?,?,?,?)', (url, digest, '2026-11-29', 200, zlib.compress(body)))
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W, 'school_domains', lambda school: ['school.edu'])
    monkeypatch.setattr(W.P, 'data', lambda name, school=None: tmp_path / name)
    row = dict(pi='Ada Example', coverage='website', url=url, sha256=digest,
               reason_code='pi_homepage_only_no_lab_site', checks=[dict(source='candidate_site',
               url=url, final_url='https://lab.example/', result='ok', sha256=digest)])
    out = W.verify_websites('unknown-fixture', {'labs': [row]})['labs'][0]
    assert out['coverage'] == 'website' and out['verified']
    assert out['url'] == url and out['sha256'] == digest


def record(code='lab_site', url='https://school.edu/lab/'):
    return {'pi': 'Ada Example', 'audited_at': '2026-11-07', 'lab_page': {
        'status': 'found' if code == 'lab_site' else 'none_found', 'reason_code': code,
        'reason': 'A recorded search outcome', 'urls': {'lab_site': url},
        'source': 'prior_pass', 'evidence': {'sha256': 'a' * 64},
        'checks': [{'source': 'school_profile', 'url': 'https://school.edu/people/ada',
                    'at': '2026-11-07', 'result': 'ok'}]}}


def test_moved_site_is_a_reason_not_a_school_website():
    r = W.entry(record('site_at_other_institution'))
    assert r['coverage'] == 'reason' and r['kind'] == 'other_institution_site'
    assert W.counts({'labs': [r]})['website'] == 0


def test_empty_checks_cannot_satisfy_coverage():
    rec = record('no_web_presence_found', None)
    rec['lab_page']['checks'] = []
    assert W.entry(rec)['coverage'] == 'pending'
    rec['lab_page']['checks'] = [{'source': 'openalex_author', 'url': 'https://openalex.org/A1',
                                 'at': '2026-11-07', 'result': 'no_homepage_field_in_schema'}]
    assert W.entry(rec)['coverage'] == 'pending'


def test_missing_hash_and_missing_provenance_are_pending():
    rec = record()
    rec['lab_page']['evidence'] = {}
    rec['lab_page'].pop('source')
    e = W.entry(rec)
    assert e['coverage'] == 'pending'
    assert {'page_capture_hash_missing', 'discovery_source_missing'} <= set(e['evidence_gaps'])


def test_official_provenance_is_separate_from_url_capture():
    rec = record()
    e = W.entry(rec)
    assert e['coverage'] == 'website'
    assert not W.counts({'labs': [e]})['official_provenance_complete']
    rec['lab_page']['checks'].append({'source': 'school_profile_link', 'url': rec['lab_page']['urls']['lab_site'],
                                    'on': 'https://school.edu/people/ada', 'at': '2026-11-07', 'result': 'listed'})
    assert W.counts({'labs': [W.entry(rec)]})['official_provenance_complete']


def test_missing_and_stale_audits_preserve_every_current_pi(tmp_path, monkeypatch):
    (tmp_path / 'pis.json').write_text(json.dumps([{'pi': 'Ada Example'}, {'pi': 'New PI'}]))
    monkeypatch.setattr(W.P, 'data', lambda name, school: tmp_path / name)
    doc = W.build('newschool')
    assert len(doc['labs']) == 2 and W.counts(doc)['neither'] == 2
    with gzip.open(tmp_path / 'labpage-audit.jsonl.gz', 'wt') as f:
        f.write(json.dumps(record()) + '\n')
        stale = record()
        stale['pi'] = 'Former excluded PI'
        f.write(json.dumps(stale) + '\n')
    doc = W.build('newschool')
    assert [r['pi'] for r in doc['labs']] == ['Ada Example', 'New PI']
    assert W.counts(doc)['neither'] == 1


def test_gate_rejects_an_explicitly_unverified_selected_website():
    row = W.entry(record())
    row['verified'] = False
    assert any('ownership is unverified' in b for b in W.gate({'labs': [row]}, ['Ada Example']))


def website_cohort_fixture(tmp_path, monkeypatch, package, census, additions=(), overrides=None):
    import stage_gate as G
    files = {'pis.json': package, 'census-faculty.json': {'faculty': census},
             'census-additions.json': list(additions)}
    for name, value in files.items():
        (tmp_path / name).write_text(json.dumps(value))
    monkeypatch.setattr(W.P, 'data', lambda name, school=None, **kw: tmp_path / name)
    monkeypatch.setattr(G.CO, 'section', lambda *a, **kw: overrides or {})


def test_newly_accepted_pi_is_pending_without_rebuilding_science(tmp_path, monkeypatch):
    package = [{'pi': 'Ada Example'}]
    website_cohort_fixture(tmp_path, monkeypatch, package, [{'name': 'Ada Example', 'is_pi': True}],
                           additions=[{'name': 'New PI', 'is_pi': True}])
    before = (tmp_path / 'pis.json').read_bytes()
    doc = W.build('cohort-fixture')
    assert doc['pi_keys'] == ['Ada Example', 'New PI']
    assert all(r['coverage'] == 'pending' and r['evidence_gaps'] == ['audit_record_missing'] for r in doc['labs'])
    assert (tmp_path / 'pis.json').read_bytes() == before


def test_website_cohort_uses_native_groups_and_keeps_package_alias(tmp_path, monkeypatch):
    pid = ['https://dblp.org/pid/c/LeizhenCai']
    census = [{'name': 'CAI Leizhen', 'is_pi': True, 'dblp': pid},
              {'name': 'Leizhen Cai', 'is_pi': True, 'dblp': pid}]
    website_cohort_fixture(tmp_path, monkeypatch, [{'pi': 'Leizhen Cai'}], census)
    with gzip.open(tmp_path / 'labpage-audit.jsonl.gz', 'wt') as f:
        rec = record()
        rec['pi'] = 'CAI Leizhen'
        f.write(json.dumps(rec) + '\n')
    doc = W.build('cohort-fixture')
    assert doc['pi_keys'] == ['Leizhen Cai']
    assert doc['labs'][0] == W.entry(dict(record(), pi='Leizhen Cai'))


def test_website_cohort_respects_display_names_and_reviewed_exclusions(tmp_path, monkeypatch):
    census = [{'name': 'Original Name', 'is_pi': True}, {'name': 'Excluded PI', 'is_pi': True}]
    website_cohort_fixture(tmp_path, monkeypatch, [{'pi': 'Shown Name'}, {'pi': 'Excluded PI'}], census,
                           overrides={'Original Name': {'display_name': 'Shown Name'},
                                      'Excluded PI': {'exclude': True}})
    with gzip.open(tmp_path / 'labpage-audit.jsonl.gz', 'wt') as f:
        rec = record()
        rec['pi'] = 'Original Name'
        f.write(json.dumps(rec) + '\n')
    doc = W.build('cohort-fixture')
    assert doc['pi_keys'] == ['Shown Name']
    assert doc['labs'][0] == W.entry(dict(record(), pi='Shown Name'))


def test_unchanged_website_cohort_preserves_package_order_and_old_outcomes(tmp_path, monkeypatch):
    package = [{'pi': 'Second PI'}, {'pi': 'Ada Example'}]
    census = [{'name': 'Ada Example', 'is_pi': True}, {'name': 'Second PI', 'is_pi': True}]
    website_cohort_fixture(tmp_path, monkeypatch, package, census)
    with gzip.open(tmp_path / 'labpage-audit.jsonl.gz', 'wt') as f:
        f.write(json.dumps(record()) + '\n')
    doc = W.build('cohort-fixture')
    assert [r['pi'] for r in doc['labs']] == ['Second PI', 'Ada Example']
    assert doc['labs'][1] == W.entry(record())


def test_empty_accepted_cohort_does_not_restore_old_package_pis(tmp_path, monkeypatch):
    website_cohort_fixture(tmp_path, monkeypatch, [{'pi': 'Old PI'}], [])
    assert W.build('cohort-fixture')['labs'] == []


@pytest.mark.parametrize('package_key,census,expected', [
    ('Shared Legacy', [{'name': 'Alice Alpha', 'is_pi': True, 'aliases': ['Shared Legacy']},
                       {'name': 'Bob Beta', 'is_pi': True, 'aliases': ['Shared Legacy']}],
     {'Alice Alpha': 'pending', 'Bob Beta': 'pending'}),
    ('Bob Beta', [{'name': 'Alice Alpha', 'is_pi': True, 'aliases': ['Bob Beta']},
                  {'name': 'Bob Beta', 'is_pi': True}],
     {'Alice Alpha': 'pending', 'Bob Beta': 'website'}),
])
def test_ambiguous_alias_cannot_drop_a_pi_or_lend_another_persons_audit(
        tmp_path, monkeypatch, package_key, census, expected):
    website_cohort_fixture(tmp_path, monkeypatch, [{'pi': package_key}], census)
    with gzip.open(tmp_path / 'labpage-audit.jsonl.gz', 'wt') as f:
        f.write(json.dumps(dict(record(), pi=package_key)) + '\n')
    doc = W.build('cohort-fixture')
    assert {r['pi']: r['coverage'] for r in doc['labs']} == expected
    assert doc['pi_keys'] == sorted(expected)


def test_research_group_detail_is_a_lab_site_but_group_index_is_not():
    assert W.site_kind('https://institute.example/en/research/groups/ada') == 'lab_site'
    assert W.site_kind('https://institute.example/en/research/groups/') == 'pi_homepage'


def test_gate_checks_every_census_pi_and_does_not_trust_coverage_label():
    row = W.entry(record())
    row['coverage'] = 'website'
    bad = W.gate({'labs': [row]}, ['Ada Example', 'Missing PI'])
    assert any('Missing PI' in x for x in bad)
    assert any('official discovery' in x for x in bad)
    row['reason_code'] = 'no_web_presence_found'
    row['checks'] = []
    row['coverage'] = 'reason'
    assert any('dated source check' in x for x in W.gate({'labs': [row]}, ['Ada Example']))


def test_access_and_archive_reasons_are_not_absence_claims():
    rec = record('no_web_presence_found', None)
    rec['lab_page']['checks'][0]['result'] = 'wayback_only_host'
    assert W.entry(rec)['reason_type'] == 'pending_archive'
    rec['lab_page']['checks'][0]['result'] = 'robots_disallowed'
    assert W.entry(rec)['reason_type'] == 'access_blocked'


def test_exact_cached_official_link_provenance(monkeypatch):
    import labpage_audit as L
    rec = record()
    rec['lab_page']['checks'][0]['sha256'] = 'b' * 64
    doc = {'labs': [W.entry(rec)]}

    class Kit:
        def __init__(self, school):
            pass

        def stored(self, url):
            return ({'status': 200, 'sha256': 'b' * 64, 'content': b'<a>lab</a>'}, {})

    monkeypatch.setattr(L, 'Kit', Kit)
    monkeypatch.setattr(L, 'site_links', lambda *args: [('http://school.edu/lab/#home', 'Lab website')])
    monkeypatch.setattr(L, 'link_base', lambda row, url: url)
    monkeypatch.setattr(L, 'SCHOOLS', {'u': {'domain': r'school\.edu'}})
    out = W.enrich_official_links('u', doc)['labs'][0]
    assert out['official_link_status'] == 'recorded'
    assert out['official_link_evidence'][0]['source_sha256'] == 'b' * 64
    assert out['listed_on'] == 'https://school.edu/people/ada'
    assert W.normalized_link('https://other.school.edu/lab/') != W.normalized_link('https://school.edu/lab/')


def test_listing_link_requires_the_pi_named_card_not_another_card_or_page():
    html = b'''<html><body><article><h3>Ada Example</h3><a href="https://lab.example/">Website</a></article>
      <article><h3>Other Person</h3><a href="https://other.example/">Website</a></article></body></html>'''
    hit = W.listing_link_context(html, 'https://school.edu/faculty/', W.normalized_link('https://lab.example/'), 'Ada Example')
    assert hit == ('https://lab.example/', 'Website', 'Ada Example Website')
    assert not W.listing_link_context(html, 'https://school.edu/faculty/', W.normalized_link('https://other.example/'), 'Ada Example')
    assert not W.listing_link_context(b'<body>Ada Example <a href="https://lab.example/">Website</a></body>',
                                     'https://school.edu/', W.normalized_link('https://lab.example/'), 'Ada Example')
    assert not W.listing_link_context(b'<div><h3>Y Z</h3><a href="https://lab.example/">Website</a></div>',
                                     'https://school.edu/', W.normalized_link('https://lab.example/'), 'Y Z')


def test_cached_archive_listing_link_is_valid_official_provenance(monkeypatch):
    import labpage_audit as L
    import zlib
    rec = record()
    rec['lab_page']['checks'][0].update(source='department_listing', url='https://school.edu/faculty/')
    doc = {'labs': [W.entry(rec)]}
    page = {'url': 'https://school.edu/faculty/', 'status': 200, 'sha256': 'b' * 64,
            'capture_url': 'https://web.archive.org/web/20200101id_/https://school.edu/faculty/',
            'content': zlib.compress(b'<article><h3>Example, Ada</h3><a href="/lab/">Website</a></article>')}

    class Kit:
        def __init__(self, school):
            pass

        def stored(self, url):
            return (page if url.startswith('https://web.archive.org/') else None), {}

        def src_of(self, url):
            return page['capture_url']

    monkeypatch.setattr(L, 'Kit', Kit)
    monkeypatch.setattr(L, 'SCHOOLS', {'u': {'domain': r'school\.edu'}})
    out = W.enrich_official_links('u', doc)['labs'][0]
    assert out['official_link_status'] == 'recorded'
    check = out['official_link_evidence'][0]
    assert check['source'] == 'department_listing_link'
    assert check['source_quote'] == 'Example, Ada Website'
    assert check['source_capture_url'] == page['capture_url']
    assert not W.gate(doc, ['Ada Example'])


def test_cached_profile_lab_chain_retains_each_literal_href_hash_and_date():
    profile = {'url':'https://school.edu/people/ada', 'content':b'<a href="https://lab.example/">Research lab</a>',
               'sha256':'a'*64, 'fetched_at':'2026-11-01'}
    lab = {'status':200, 'url':'https://lab.example/', 'content':b'<a href="people/">People</a>',
           'sha256':'b'*64, 'fetched_at':'2026-11-02'}
    target = 'https://lab.example/people/'
    check = W.cached_profile_chain(profile, profile['url'], target, lambda url:lab, lambda page,url:url)
    assert check['source']=='official_link_chain'
    assert [c['href'] for c in check['provenance_chain']]==['https://lab.example/','people/']
    assert [c['source_sha256'] for c in check['provenance_chain']]==['a'*64,'b'*64]
    assert W.official_check(check,target)
    check['provenance_chain'][1]['source_sha256']=None
    assert not W.official_check(check,target)
    lab['content']=b'<a href="other/">People</a>'
    assert not W.cached_profile_chain(profile,profile['url'],target,lambda url:lab,lambda page,url:url)


def test_archive_pending_is_unresolved_at_gate():
    rec = record('no_web_presence_found', None)
    rec['lab_page']['checks'][0]['result'] = 'wayback_only_host'
    e = W.entry(rec)
    assert any('archive evidence pending' in x for x in W.gate({'labs': [e]}, ['Ada Example']))


def test_cross_host_cached_homepage_chain_requires_named_pi_and_exact_destination():
    profile = {'url': 'https://school.edu/people/ada',
               'content': b'<a href="https://old.example/~ada/">Personal website</a>',
               'sha256': 'a'*64, 'fetched_at': '2026-11-01'}
    old = {'status': 200, 'content': b'<h1>Ada Example</h1><a href="https://new.example/ada/">New homepage</a>',
           'sha256': 'b'*64, 'fetched_at': '2026-11-02'}
    target = 'https://new.example/ada/'
    args = (profile, profile['url'], target, lambda url: old, lambda page, url: url)
    assert W.cached_profile_chain(*args) is None
    assert W.cached_profile_chain(*args, pi='Grace Example') is None
    check = W.cached_profile_chain(*args, pi='Ada Example')
    assert check['intermediate_identity_quote'] == 'Ada Example'
    assert W.official_check(check, target)
    assert [c['source_sha256'] for c in check['provenance_chain']] == ['a'*64, 'b'*64]
    old['content'] = b'<h1>Ada Example</h1><a href="https://new.example/other/">Other homepage</a>'
    assert W.cached_profile_chain(*args, pi='Ada Example') is None


def test_cross_host_chain_rejects_generic_research_navigation():
    profile = {'url': 'https://school.edu/people/ada',
               'content': b'<a href="https://research.example/">Research</a>',
               'sha256': 'a'*64, 'fetched_at': '2026-11-01'}
    def unexpected_lookup(url):
        raise AssertionError('Generic navigation must not be used as a personal link')
    assert W.cached_profile_chain(profile, profile['url'], 'https://new.example/',
                                  unexpected_lookup, lambda page, url: url, pi='Ada Example') is None


def test_dated_publication_page_is_not_a_lab_website():
    rec = record(url='https://cyber.harvard.edu/publications/2016/Cybersecurity/Dont_Panic')
    row = W.entry(rec)
    assert row['coverage'] == 'pending'
    assert 'selected_url_is_research_output' in row['evidence_gaps']
    assert any('research-output' in b for b in W.gate({'labs': [row]}, ['Ada Example']))


def test_institutional_profile_hostname_is_not_a_lab_homepage():
    import labpage_audit as L
    url = 'https://profiles.stanford.edu/ada-example'
    assert L.is_profile(url, r'stanford\.edu')
    row = W.entry(record(url=url))
    assert any('institutional profile card' in b for b in W.gate({'labs': [row]}, ['Ada Example']))
    assert not L.is_profile('https://ada.stanford.edu/', r'stanford\.edu')


def test_identity_indices_cv_documents_and_publication_indexes_remain_gaps():
    for url in ['https://orcid.org/0000-0000-0000-0001', 'https://ada.example/cv.pdf',
                'https://lab.school.edu/publications/2024', 'https://lab.school.edu/publications/']:
        row = W.entry(record(url=url))
        assert row['coverage'] == 'pending'
        assert W.gate({'labs': [row]}, ['Ada Example'], require_official=False)
    assert W.entry(record(url='https://lab.school.edu/people/'))['coverage'] == 'website'


def test_cache_refresh_preserves_review_only_for_identical_source_or_reviewed_alias():
    old = W.entry(record())
    old.update(coverage='pending', review_note='Directory index, not a PI homepage')
    previous = {'school': 'u', 'labs': [old]}
    current = {'school': 'u', 'labs': [W.entry(record())]}
    assert W.preserve_reviewed_entries(previous, current)['labs'][0]['coverage'] == 'pending'
    changed = W.entry(record())
    changed['sha256'] = 'b' * 64
    assert W.preserve_reviewed_entries(previous, {'school':'u','labs':[changed]})['labs'][0]['coverage'] == 'website'
    old['classification_review'] = {'reviewed_alias': 'A Example'}
    missing = {'pi':'Ada Example','status':'unaudited','coverage':'pending'}
    assert W.preserve_reviewed_entries(previous, {'school':'u','labs':[missing]},
                                      aliases={'Ada Example':['A Example']})['labs'][0].get('preserved_review_on_refresh')
    assert not W.preserve_reviewed_entries(previous, {'school':'u','labs':[missing]}, aliases={})['labs'][0].get('preserved_review_on_refresh')


def test_refresh_retains_reviewed_relocation_replacement_only_for_same_stub_hash():
    old = W.entry(record(url='https://lab.example/new'))
    old['classification_review']={'old_url':'https://lab.example/old','source':{'sha256':'b'*64}}
    current = W.entry(record(url='https://lab.example/old'))
    current['sha256'] = 'b'*64
    doc = W.preserve_reviewed_entries({'school':'u','labs':[old]}, {'school':'u','labs':[current]})
    assert doc['labs'][0]['url']=='https://lab.example/new'


def test_refresh_imports_landing_cache_without_transferring_old_review(monkeypatch):
    import labpage_audit as L
    imported = []
    rec = record()
    rec['students'] = {'page_status': 'audited'}
    rec['papers'] = {'pubs_page_status': 'audited'}
    new_lp = {**rec['lab_page'], 'urls': {'lab_site': 'https://school.edu/new-lab/'}}

    class Kit:
        def __init__(self, school):
            pass

        def import_school_web(self, path, urls):
            imported.extend(urls)

    monkeypatch.setattr(L, 'Kit', Kit)
    monkeypatch.setattr(L, 'load_ctx', lambda *a, **kw: {'pis': [{'pi': 'Ada Example'}], 'cfg': {'domain': r'school\.edu'}})
    monkeypatch.setattr(L, 'read_discovery', lambda s: {'Ada Example': {
        'chosen': {'lab_site': 'https://school.edu/new-lab/'}, 'checked_at': '2026-11-07',
        'checks': [{'source': 'school_profile', 'url': 'https://school.edu/people/ada'}]}})
    monkeypatch.setattr(L, 'lab_record', lambda *a: (new_lp, {}))
    out = W.refresh_records('u', {'Ada Example': rec})['Ada Example']
    assert set(imported) == {'https://school.edu/new-lab/', 'https://school.edu/people/ada'}
    assert out['students']['page_status'] == 'pending_review'
    assert out['papers']['pubs_page_status'] == 'pending_review'


def test_invalid_cached_selection_uses_verified_alternative_or_remains_pending(monkeypatch):
    import labpage_audit as L
    rec = record()
    bad_url = 'https://school.edu/publications/2020/a-report'
    good_url = 'https://school.edu/ada/'
    discovery = {'Ada Example': {'chosen': {'lab_site': bad_url}, 'checked_at': '2026-11-07',
                 'checks': [{'source': 'candidate_site', 'url': good_url, 'result': 'ok'}],
                 'sites': [{'url': good_url, 'other_school': False}]}}

    class Kit:
        def __init__(self, school):
            pass

        def import_school_web(self, *args):
            pass

    monkeypatch.setattr(L, 'Kit', Kit)
    monkeypatch.setattr(L, 'load_ctx', lambda *a, **kw: {'pis': [{'pi': 'Ada Example'}], 'cfg': {'domain': r'school\.edu'}})
    monkeypatch.setattr(L, 'read_discovery', lambda s: discovery)
    monkeypatch.setattr(L, 'lab_record', lambda kit, ctx, pi, disc: (
        {**rec['lab_page'], 'urls': {'lab_site': disc[pi['pi']]['chosen'].get('lab_site')}}, {}))
    out = W.refresh_records('u', {})['Ada Example']
    assert out['lab_page']['urls']['lab_site'] == good_url
    assert not out['website_review_needed']
    discovery['Ada Example']['chosen'] = {'lab_site': bad_url}
    discovery['Ada Example']['sites'] = []
    out = W.refresh_records('u', {})['Ada Example']
    assert out['website_review_needed']
    assert W.entry(out)['coverage'] == 'pending'


def test_blocked_reason_never_claims_an_archive_has_no_capture():
    rec = record('host_blocked_by_robots', None)
    rec['lab_page']['reason'] = 'robots.txt disallows site; Wayback holds no capture'
    rec['lab_page']['checks'][0]['result'] = 'robots_disallowed'
    row = W.entry(rec)
    assert row['reason_type'] == 'access_blocked'
    assert 'holds no capture' not in row['reason']
    assert 'school_profile https://school.edu/people/ada: robots_disallowed' in row['reason']
    assert row['upstream_audit_reason'] == rec['lab_page']['reason']


def test_website_refresh_does_not_claim_students_were_audited():
    rec = record('pi_homepage_only_no_lab_site')
    rec['lab_page']['reason'] = 'PI homepage was audited for students and papers'
    assert 'audited' not in W.entry(rec)['reason']


def test_stored_listing_links_record_only_the_pi_named_card_and_skip_malformed_urls():
    import stored_listing_links as SL
    html = ('<article><h3>Example, Ada</h3><a href="https://lab.example/">Website</a></article>'
            '<article><h3>Other, Bob</h3><a href="https://other.example/">Website</a></article>')
    caps = [('https://school.edu/people/', 'https://web.archive.org/web/20220101id_/https://school.edu/people/', '2026-01-01T00:00:00', 'a' * 64, '20220101', html)]

    def row(pi, url):
        return {'pi': pi, 'url': url, 'coverage': 'website', 'official_link_status': 'not_recorded'}
    doc = {'labs': [row('Ada Example', 'http://lab.example'), row('Ada Example2', 'https://other.example/'),
                    row('Bob Other', 'http://http://https://other.example/')]}
    found = SL.scan(doc, caps)
    assert list(found) == ['Ada Example']
    ada = doc['labs'][0]
    assert ada['official_link_status'] == 'recorded' and ada['official_link_evidence'][0]['source_sha256'] == 'a' * 64
    assert doc['labs'][1]['official_link_status'] == 'not_recorded'   # another PI's card never certifies this row
    assert doc['labs'][2]['official_link_status'] == 'not_recorded'   # malformed registered URL is a data error first
    assert not SL.well_formed('http://http://https://x.github.io/') and SL.well_formed('https://x.github.io/a')


def test_alias_attach_needs_exact_path_alias_host_and_the_pi_named():
    import stored_listing_links as SL
    al = [frozenset({'www.eecs.umich.edu', 'web.eecs.umich.edu'})]
    page = '<html><body>Ada Example, professor. Research.</body></html>'
    rows = [('http://web.eecs.umich.edu/~ada/', 'https://web.archive.org/web/2022id_/http://web.eecs.umich.edu/~ada/', '2026-01-01', 'b' * 64, page),
            ('https://www.ics.uci.edu/~bob/', 'cap2', '2026-01-01', 'c' * 64, page.replace('Ada', 'Bob'))]

    def row(pi, url):
        return {'pi': pi, 'url': url, 'coverage': 'pending', 'evidence_gaps': ['page_capture_hash_missing']}
    doc = {'labs': [row('Ada Example', 'http://www.eecs.umich.edu/~ada'), row('Bob Example', 'http://www.eecs.umich.edu/~bob/'),
                    row('Cy Example', 'http://www.eecs.umich.edu/~ada/x')]}
    found = SL.attach_aliased_captures(doc, rows, al)
    assert list(found) == ['Ada Example']
    ada = doc['labs'][0]
    assert ada['sha256'] == 'b' * 64 and ada['coverage'] == 'website' and ada['evidence_gaps'] == [] and 'Example' in ada['evidence']['quote']
    assert doc['labs'][1]['coverage'] == 'pending'   # the same path on another host (uci) is never an alias
    assert doc['labs'][2]['coverage'] == 'pending'   # a longer path is not a prefix match


def test_gzip_listing_and_profile_chain_preserve_literal_links_and_name_scope():
    import zlib
    page = b'<article><h3>Ada Example</h3><a href="https://lab.example/">Research lab</a></article>'
    for body in (page, zlib.compress(page), gzip.compress(page), zlib.compress(gzip.compress(page))):
        hit = W.listing_link_context(body, 'https://school.edu/faculty/', W.normalized_link('https://lab.example/'), 'Ada Example')
        assert hit and hit[1] == 'Research lab'
        assert not W.listing_link_context(body, 'https://school.edu/faculty/', W.normalized_link('https://lab.example/'), 'Other Person')
        assert list(W.literal_links(body, 'https://school.edu/faculty/')) == [('https://lab.example/', 'Research lab', 'https://lab.example/')]
    profile = {'content': zlib.compress(gzip.compress(page)), 'sha256': 'a' * 64, 'fetched_at': '2026-11-27'}
    lab = {'status': 200, 'content': zlib.compress(gzip.compress(b'<h1>Ada Example</h1><a href="people/">People</a>')),
           'sha256': 'b' * 64, 'fetched_at': '2026-11-27'}
    check = W.cached_profile_chain(profile, 'https://school.edu/faculty/ada', 'https://lab.example/people/',
                                   lambda u: lab, lambda p, u: u, pi='Ada Example')
    assert [p['source_sha256'] for p in check['provenance_chain']] == ['a' * 64, 'b' * 64]
    assert W.official_check(check, 'https://lab.example/people/')


def test_gzip_site_and_people_captures_are_read_without_rehashing_evidence(tmp_path, monkeypatch):
    import hashlib
    import sqlite3
    import zlib
    db = tmp_path / 'captures.sqlite'
    root, people = 'https://lab.example/', 'https://lab.example/people/'
    original_root = gzip.compress(b'<h1>Example Systems Lab</h1>')
    original_people = gzip.compress(b'<h2>Faculty</h2><p>Ada Example</p>')
    root_sha = hashlib.sha256(original_root).hexdigest()
    people_sha = hashlib.sha256(original_people).hexdigest()
    con = sqlite3.connect(db)
    con.execute('create table captures(url text, sha256 text, fetched_at text, status int, content blob)')
    values = [(root, root_sha, '2026-11-27', 200, zlib.compress(original_root)),
              (people, people_sha, '2026-11-27', 200, zlib.compress(original_people))]
    con.executemany('insert into captures values (?,?,?,?,?)', values); con.commit()
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W.P, 'data', lambda name, school=None: tmp_path / name)
    row = {'pi': 'Ada Example', 'coverage': 'website', 'url': root, 'sha256': root_sha,
           'official_link_status': 'recorded', 'checks': [
               {'source': 'school_profile_link', 'url': root, 'on': 'https://school.edu/ada', 'result': 'listed'},
               {'source': 'people_link', 'url': people, 'on': root, 'result': 'ok', 'sha256': people_sha}]}
    out = W.verify_websites('unknown-fixture', {'labs': [row]})['labs'][0]
    assert out['verified'] and out['verified_via']['sha256'] == people_sha
    assert out['sha256'] == root_sha
    caps = W.stored_captures('unknown-fixture', {people})
    assert caps[people][0] == people_sha and 'Ada Example' in caps[people][2]
    assert con.execute('select url,sha256,fetched_at,status,content from captures order by rowid').fetchall() == values
    assert hashlib.sha256(zlib.decompress(values[1][4])).hexdigest() == people_sha
    con.close()


def test_corrupt_gzip_cannot_supply_names_or_links():
    bad = b'\x1f\x8btruncated <h1>Ada Example</h1><a href="https://lab.example/">Lab</a>'
    assert W.capture_body_view(bad) == b''
    assert not list(W.literal_links(bad, 'https://school.edu/'))
    assert not W.listing_link_context(bad, 'https://school.edu/', W.normalized_link('https://lab.example/'), 'Ada Example')


def test_gzip_official_profile_enrichment_keeps_the_original_capture_identity(monkeypatch):
    import labpage_audit as L
    original = gzip.compress(b'<h1>Ada Example</h1><a href="https://school.edu/lab/">Homepage</a>')
    profile = {'status': 200, 'content': original, 'sha256': 'b' * 64, 'fetched_at': '2026-11-27'}
    class Kit:
        def __init__(self, school):pass
        def stored(self, url):return profile, {}
    def links(kit, page, base):
        assert page['content'].startswith(b'<h1>Ada Example</h1>')
        assert page['sha256'] == profile['sha256']
        return [(u, t) for u, t, href in W.literal_links(page['content'], base)]
    monkeypatch.setattr(L, 'Kit', Kit)
    monkeypatch.setattr(L, 'site_links', links)
    monkeypatch.setattr(L, 'SCHOOLS', {'u': {'domain': r'school\.edu'}})
    doc = W.enrich_official_links('u', {'labs': [W.entry(record())]})
    check = doc['labs'][0]['official_link_evidence'][0]
    assert check['source_sha256'] == 'b' * 64
    assert check['linked_url'] == 'https://school.edu/lab/'
    assert profile['content'] == original


def test_faculty_cms_space_is_personal_despite_dedicated_university_host():
    import lab_websites as W
    assert W.site_kind('https://shi.buaa.edu.cn/wangzhiyuan/zh_CN/index.htm', domains=['buaa.edu.cn']) == 'pi_homepage'
    assert W.site_kind('https://faculty.ustc.edu.cn/person/en/index.htm', domains=['ustc.edu.cn']) == 'pi_homepage'
    assert W.site_kind('https://vision.example.edu/', domains=['example.edu']) == 'lab_site'


@pytest.mark.parametrize('url', ['https://homepages.inf.ed.ac.uk/jcheney', 'https://blog.inf.ed.ac.uk/bfranke'])
def test_shared_faculty_host_needs_group_content_for_lab_kind(url):
    import lab_websites as W
    assert W.site_kind(url, domains=['ed.ac.uk']) == 'pi_homepage'
    assert W.site_kind(url, 'Programming Languages Research Group', domains=['ed.ac.uk']) == 'lab_site'
    assert W.site_kind(url, domains=['ed.ac.uk'], lists_members=True) == 'lab_site'
    assert W.site_kind('https://vision.ed.ac.uk/', domains=['ed.ac.uk']) == 'lab_site'
    assert W.site_kind('https://blog.inf.ed.ac.uk/~person/', 'Research Group',
                       domains=['ed.ac.uk'], lists_members=True) == 'pi_homepage'


def test_shared_sloan_faculty_host_requires_own_group_evidence():
    import lab_websites as W
    url = 'https://mitmgmtfaculty.mit.edu/abonatti/'
    assert W.site_kind(url, 'Alessandro Bonatti - MIT Sloan faculty personal website',
                       domains=['mit.edu']) == 'pi_homepage'
    assert W.site_kind(url, 'Decision Research Group', domains=['mit.edu']) == 'lab_site'
    assert W.site_kind(url, domains=['mit.edu'], lists_members=True) == 'lab_site'
    assert W.site_kind('https://vision.mit.edu/', domains=['mit.edu']) == 'lab_site'
    assert W.site_kind('https://mitmgmtfaculty.mit.edu/~person/', 'Research Group',
                       domains=['mit.edu'], lists_members=True) == 'pi_homepage'


def test_individual_university_user_directory_has_personal_path_precedence():
    import lab_websites as W
    assert W.site_kind('https://csg.csail.mit.edu/Users/arvind/', 'Research Group',
                       domains=['mit.edu'], lists_members=True) == 'pi_homepage'
    assert W.site_kind('https://csg.csail.mit.edu/Users/', 'Research Group',
                       domains=['mit.edu'], lists_members=True) == 'lab_site'
    assert W.site_kind('https://csg.csail.mit.edu/Users/index.html', 'Research Group',
                       domains=['mit.edu'], lists_members=True) == 'lab_site'


def test_mit_charter_distinguishes_csail_cards_from_owned_sites(monkeypatch):
    from pathlib import Path
    import tomllib
    import labpage_audit as LA
    import school_config as SC
    with (Path(__file__).resolve().parents[1] / 'schools' / 'mit.toml').open('rb') as stream:
        charter = tomllib.load(stream)
    monkeypatch.setattr(SC, '_cache', {'mit': charter})
    monkeypatch.setattr(LA, 'PROFILE_PAGES', [])
    LA.set_profile_pages('mit')
    for url in ['http://www.csail.mit.edu/user/801',
                'https://csail.mit.edu/user/1792',
                'https://www.csail.mit.edu/person/daniel-jackson']:
        assert 'selected_url_is_profile_card' in W.selection_gaps(url)
    for url in ['https://www.csail.mit.edu/research/model-based-embedded-and-robotics-systems-group',
                'https://people.csail.mit.edu/asolar/',
                'https://csg.csail.mit.edu/Users/arvind/']:
        assert 'selected_url_is_profile_card' not in W.selection_gaps(url)


def test_faculty_cms_individual_research_output_is_not_a_homepage():
    import lab_websites as W
    assert 'selected_url_is_research_output' in W.selection_gaps('https://shi.buaa.edu.cn/wangzulin/en/lwcg/188339/content/22553.htm')
    assert 'selected_url_is_research_output' not in W.selection_gaps('https://shi.buaa.edu.cn/wangzulin/en/index.htm')


@pytest.mark.parametrize('case,verified', [('decoded_legacy', False), ('different_document', False), ('faithful_append', True)])
def test_verification_requires_original_digest_and_selected_document(tmp_path, monkeypatch, case, verified):
    import hashlib
    import sqlite3
    import zlib
    url = 'https://lab.example/'
    original = gzip.compress(b'<h1>Ada Example</h1><p>Example University research laboratory</p>')
    digest = hashlib.sha256(original).hexdigest()
    body = gzip.decompress(original) if case != 'different_document' else original
    source = 'https://lab.example/news/appointment' if case == 'different_document' else url
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text, sha256 text, fetched_at text, status int, content blob)')
        con.execute('insert into captures values (?,?,?,?,?)', (source, digest, '2026-12-13', 200, zlib.compress(body)))
        if case == 'faithful_append':
            con.execute('insert into captures values (?,?,?,?,?)', (url, digest, '2026-12-13', 200, zlib.compress(original)))
        before = con.execute('select * from captures').fetchall()
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', coverage='website', url=url, sha256=digest)
    out = W.verify_websites('unknown-fixture', {'labs': [row]})['labs'][0]
    assert out['verified'] is verified
    assert out['url'] == url and out['sha256'] == digest
    with sqlite3.connect(db) as con:
        assert con.execute('select * from captures').fetchall() == before


def test_capture_bound_review_does_not_verify_a_changed_snapshot(tmp_path, monkeypatch):
    row = dict(pi='Ada Example', coverage='website', url='https://lab.example/', sha256='b' * 64)
    monkeypatch.setattr(W, 'capture_stores', lambda school: [])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ada Example', row['url']): dict(decision='verified', sha256='a' * 64, reason='Reviewed original only')})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    out = W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]
    assert out['verified'] is False
    assert out['sha256'] == 'b' * 64


@pytest.mark.parametrize('selected_year,verified', [('2020', True), ('2021', False)])
def test_archived_selected_url_requires_its_actual_capture_version(tmp_path, monkeypatch, selected_year, verified):
    import hashlib
    import sqlite3
    import zlib
    original_url = 'http://lab.example/people'
    actual = 'https://web.archive.org/web/20200222124511id_/' + original_url
    selected = 'https://web.archive.org/web/' + selected_year + '0222124511id_/' + original_url
    body = b'<h1>Ada Example</h1><p>Own research group</p>'
    digest = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text,capture_url text,sha256 text,status int,content blob)')
        con.execute('insert into captures values (?,?,?,?,?)', (original_url, actual, digest, 200, zlib.compress(body)))
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', coverage='website', url=selected, sha256=digest)
    assert W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]['verified'] is verified


@pytest.mark.parametrize('prior', [dict(coverage='reason', reason_code='profile_only_no_homepage'), dict(coverage='website', url='https://school.edu/ada', sha256='a' * 64)])
def test_reviewed_pending_source_retracts_completion_without_asserting_absence(tmp_path, monkeypatch, prior):
    monkeypatch.setattr(W, 'capture_stores', lambda school: [])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ada Example', 'https://school.edu/ada'): dict(person='Ada Example', url='https://school.edu/ada', decision='pending', reviewer='independent', reason='Existing source needs an actual school tie')})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', **prior)
    out = W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]
    assert out['coverage'] == out['status'] == 'pending'
    assert not out.get('url') and not out.get('reason_code')
    assert out['review_prior']['coverage'] == prior['coverage']
    assert out['pending_url'] == 'https://school.edu/ada'


@pytest.mark.parametrize('same_capture,kind', [(True, 'lab_site'), (False, 'pi_homepage')])
def test_kind_review_is_capture_bound_and_does_not_supply_ownership(tmp_path, monkeypatch, same_capture, kind):
    import hashlib
    import sqlite3
    import zlib
    body = b'<h1>Ada Example</h1><h2>Example Research Lab</h2>'
    digest = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text,sha256 text,status int,content blob)')
        con.execute('insert into captures values (?,?,?,?)', ('https://ada.example/', digest, 200, zlib.compress(body)))
    review = dict(person='Ada Example', url='https://ada.example/', decision='kind_review', kind_review=dict(sha256=digest if same_capture else 'a' * 64, reviewer='independent', note='lists members: False; group heading: Example Research Lab'))
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ada Example', review['url']): review})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', coverage='website', kind='pi_homepage', url=review['url'], sha256=digest)
    out = W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]
    assert out['kind'] == kind and out['verified']
    monkeypatch.setattr(W, 'capture_stores', lambda school: [])
    row = dict(pi='Ada Example', coverage='website', kind='pi_homepage', url=review['url'], sha256=digest)
    assert W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]['verified'] is False


def test_legacy_cache_without_document_metadata_cannot_verify_a_site(tmp_path, monkeypatch):
    import hashlib
    import sqlite3
    import zlib
    body = b'<h1>Ada Example</h1>'
    digest = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'legacy.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(sha256 text,content blob)')
        con.execute('insert into captures values (?,?)', (digest, zlib.compress(body)))
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', coverage='website', url='https://ada.example/', sha256=digest)
    out = W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]
    assert out['verified'] is False and out['url'] == row['url']


@pytest.mark.parametrize('prior_coverage', ['website', 'reason'])
@pytest.mark.parametrize('matching_document', [True, False])
def test_reviewed_discovery_verifies_its_replacement_original(tmp_path, monkeypatch, prior_coverage, matching_document):
    import hashlib
    import sqlite3
    import zlib
    url = 'https://ada.example/'
    body = b'<h1>Ada Example</h1><p>Professor at Example University</p>'
    digest = hashlib.sha256(body).hexdigest()
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text,status int,sha256 text,content blob)')
        con.execute('insert into captures values (?,?,?,?)', (url if matching_document else url + 'news', 200, digest, zlib.compress(body)))
    review = dict(person='Ada Example', url=url, decision='website_found', sha256=digest,
                  reviewer='source-reviewer', name_quote='Ada Example', tie_quote='Professor at Example University', reason='Exact own homepage source')
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {('Ada Example', url): review})
    monkeypatch.setattr(W.P, 'data', lambda *args: tmp_path / 'absent.json')
    row = dict(pi='Ada Example', coverage=prior_coverage)
    old_evidence = dict(url='https://old.example/', sha256='a' * 64, source='old_capture')
    if prior_coverage == 'website':
        row.update(url='https://old.example/', sha256='a' * 64, evidence=old_evidence)
    out = W.verify_websites('unknown-fixture', dict(labs=[row]))['labs'][0]
    assert out['url'] == url and out['sha256'] == digest
    assert (out['evidence']['url'], out['evidence']['sha256']) == (url, digest)
    if prior_coverage == 'website':
        assert out['review_prior']['evidence'] == old_evidence
        assert old_evidence['url'] == 'https://old.example/'
    assert out['verified'] is matching_document
    if not matching_document:
        assert out['unverified_reason'] == 'stored capture belongs to a different document URL'


@pytest.mark.parametrize('case, expected', [
    ('canonical_mononym', True),
    ('wrong_document_url', False),
    ('changed_original_bytes', False),
    ('unexplained_form', False),
    ('given_name_only', False),
    ('embedded_in_other_name', False),
])
def test_reviewed_canonical_mononym_keeps_original_and_full_name_requirements(tmp_path, monkeypatch, case, expected):
    """Arvind's complete name is one word; an ordinary given name is not a complete name."""
    import hashlib
    import sqlite3
    import zlib

    person = 'Ada Example' if case == 'given_name_only' else 'Arvind'
    form = 'Ada' if case == 'given_name_only' else 'Arvind'
    page_name = 'Arvindeer' if case == 'embedded_in_other_name' else form
    body = f'<h1>{page_name}</h1><p>Professor at Example University.</p>'.encode()
    digest = hashlib.sha256(body).hexdigest()
    url = 'https://school.edu/people/arvind/'
    stored_url = 'https://school.edu/people/another/' if case == 'wrong_document_url' else url
    stored_body = body + b' changed' if case == 'changed_original_bytes' else body
    db = tmp_path / 'captures.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('create table captures(url text, sha256 text, status int, content blob)')
        con.execute('insert into captures values (?,?,?,?)', (stored_url, digest, 200, zlib.compress(stored_body)))
    review = dict(person=person, url=url, sha256=digest, decision='website_found', reviewer='source-author',
                  reviewed_on='2026-12-20', name_quote=form, tie_quote='Professor at Example University.',
                  reason='Read the named original academic homepage.', name_form_review={
                      'page_form': form, 'why': '' if case == 'unexplained_form' else 'Literal complete registered name on the original page.'})
    monkeypatch.setattr(W, 'capture_stores', lambda school: [db])
    monkeypatch.setattr(W, 'wayback_captures', lambda school: {})
    monkeypatch.setattr(W, 'js_render_views', lambda school, shas: [])
    monkeypatch.setattr(W, 'website_review', lambda school, near=None: {(person, url): review})
    monkeypatch.setattr(W, 'school_domains', lambda school: ['school.edu'])
    monkeypatch.setattr(W, 'dept_hosts', lambda school: [])
    monkeypatch.setattr(W.P, 'data', lambda name, school=None: tmp_path / name)
    row = dict(pi=person, coverage='pending', checks=[])
    out = W.verify_websites('unknown-fixture', {'labs': [row]})['labs'][0]
    assert bool(out.get('verified')) is expected
    if expected:
        assert out['url'] == url and out['sha256'] == digest
        assert out['verification_quote'] == 'Arvind'


@pytest.mark.parametrize('url, expected', [
    ('https://resil.mit.edu/people/current-lab-members/', 'lab_site'),
    ('https://school.edu/people/lab-alumni/', 'lab_site'),
    ('https://school.edu/people/current_members/', 'lab_site'),
    ('https://school.edu/people/former-members.html', 'lab_site'),
    ('https://school.edu/people/members/', 'lab_site'),
    ('https://school.edu/people/adoe/', 'pi_homepage'),
    ('https://school.edu/Users/Arvind/', 'pi_homepage'),
    ('https://school.edu/~adoe/people/current-members/', 'pi_homepage'),
    ('https://school.edu/people/adoe/people/current-members/', 'pi_homepage'),
    ('https://school.edu/people/membersmith/', 'pi_homepage'),
])
def test_collective_people_directory_does_not_masquerade_as_a_personal_slug(url, expected):
    assert W.site_kind(url, 'Current Lab Members – Research Group', domains=['mit.edu', 'school.edu'],
                       lists_members=True) == expected

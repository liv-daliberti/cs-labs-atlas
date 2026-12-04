"""Publisher creation dates cannot move an exact edition across an appointment."""
from copy import deepcopy
import hashlib
import json
from types import SimpleNamespace

import pytest

from pihier import identity, papers, publication_dates as D
from pihier.source_metadata import digest
from test_build_rules import SCHOOL, SWEEP, put, rows_of, run_stages, write_school

pytestmark = pytest.mark.usefixtures('layout')


@pytest.fixture
def deposit(tmp_path, monkeypatch):
    monkeypatch.setattr(D.P, 'store', lambda school: tmp_path / 'stores' / school)
    work = deepcopy(SWEEP[0])
    work.update(publication_date='2019-10-24', publication_year=2019)
    names = [a['raw_author_name'] for a in work['authorships']]
    record = dict(key='journals/example/Study20', type='article', title=work['title'],
                  year=2020, authors=[[n, None] for n in names], dois=[work['doi']])
    message = dict(DOI=work['doi'], type='journal-article', title=[work['title']],
                   author=[dict(given=n.rsplit(' ', 1)[0], family=n.rsplit(' ', 1)[1]) for n in names],
                   created={'date-time': '2019-10-24T12:00:00Z'},
                   **{'published-online': {'date-parts': [[2020, 5, 1]]},
                      'published-print': {'date-parts': [[2020, 8, 1]]}})
    review = dict(decision='correct_publication_date', match=dict(oa=work['id'], doi=work['doi']),
                  title=work['title'], previous_date='2019-10-24', date='2020-05-01',
                  reviewed_by='worker', independent_reviewer='fresh-reviewer', reviewed_on='2026-12-03',
                  why='The index used DOI creation; original publisher deposit and owned edition agree.',
                  pi='Ada Lovelace', work_sha256=digest(work),
                  owned_dblp=dict(pid='https://dblp.org/pid/1', key=record['key'], record_sha256=digest(record)))
    def install():
        raw = json.dumps(dict(status='ok', **{'message-type': 'work'}, message=message)).encode()
        sha = hashlib.sha256(raw).hexdigest()
        path = D.P.store(SCHOOL) / 'metadata/publication-date-sources' / (sha + '.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        review['source'] = dict(url='https://api.crossref.org/works/' + work['doi'].replace('/', '%2F'),
                                sha256=sha, source_file=sha + '.json', format='crossref_work_json',
                                http_status=200, captured='2026-12-03T20:00:00+00:00')
        put(tmp_path, 'publication-date-review.json').write_text(json.dumps(dict(version=1, school=SCHOOL, decisions=[review])))
        return path
    install()
    ctx = SimpleNamespace(school=SCHOOL, here=tmp_path,
                          pid0={'Ada Lovelace': dict(dblp=['https://dblp.org/pid/1'])},
                          dblp_persons={'persons': {'https://dblp.org/pid/1': {'pubs': [record]}}})
    return ctx, work, review, message, record, install


def test_exact_year_correction_retains_raw_source_and_publication_proof(deposit):
    ctx, work, review, _, _, _ = deposit
    before = deepcopy(work)
    date, proof = papers.venue_version_date(work, {}, ctx)
    assert date == '2020-05-01' and work == before
    assert proof['oa_date'] == '2019-10-24'
    assert proof['source']['field'] == 'message/published-online/date-parts'
    assert proof['source']['sha256'] == review['source']['sha256']
    assert proof['independent_reviewer'] == 'fresh-reviewer'
    assert proof['owned_dblp'] == review['owned_dblp']


@pytest.mark.parametrize('failure', ['doi', 'title', 'created', 'accepted', 'partial_date', 'byline',
                                    'index', 'owned_year', 'owned_hash', 'owner', 'same_reviewer',
                                    'source_bytes', 'source_missing', 'traversal', 'status', 'url', 'uncredited_pi'])
def test_a_date_cannot_be_borrowed_from_a_changed_or_unowned_edition(deposit, failure):
    ctx, work, review, message, record, install = deposit
    if failure == 'doi': message['DOI'] = '10.1/other'
    elif failure == 'title': message['title'] = ['Another article']
    elif failure == 'created': message['created']['date-time'] = '2019-10-23T12:00:00Z'
    elif failure == 'accepted': message['accepted'] = message.pop('published-online')
    elif failure == 'partial_date': message['published-online']['date-parts'] = [[2020, 5]]
    elif failure == 'byline': message['author'][-1]['family'] = 'Namesake'
    elif failure == 'index': work['authorships'][0]['raw_author_name'] = 'Different Author'
    elif failure == 'owned_year': record['year'] = 2021; review['owned_dblp']['record_sha256'] = digest(record)
    elif failure == 'owned_hash': review['owned_dblp']['record_sha256'] = '0' * 64
    elif failure == 'owner': ctx.pid0['Ada Lovelace']['dblp'] = []
    elif failure == 'same_reviewer': review['independent_reviewer'] = review['reviewed_by']
    elif failure == 'uncredited_pi': ctx.pid0['Ada Lovelace']['names'] = ['Completely Different Person']
    path = install()
    if failure == 'source_bytes': path.write_bytes(path.read_bytes() + b' ')
    elif failure == 'source_missing': path.unlink()
    elif failure == 'traversal': review['source']['source_file'] = '../outside.json'
    elif failure == 'status': review['source']['http_status'] = 403
    elif failure == 'url': review['source']['url'] = 'https://other.example/works/' + work['doi']
    put(ctx.here, 'publication-date-review.json').write_text(json.dumps(dict(version=1, school=SCHOOL, decisions=[review])))
    with pytest.raises((ValueError, KeyError)):
        papers.venue_version_date(work, {}, ctx)


@pytest.mark.parametrize('departure, admitted', [('2020-06-30', True), ('2020-04-30', False)])
def test_native_appointment_check_uses_correct_year_without_waiving_departure(deposit, monkeypatch, departure, admitted):
    import test_build_rules as fixture
    ctx, work, _, _, _, _ = deposit
    overrides = deepcopy(fixture.OVERRIDES)
    overrides[SCHOOL]['Ada Lovelace']['periods'][0].update(start='2020-01-01', end=departure)
    monkeypatch.setattr(fixture, 'OVERRIDES', overrides)
    write_school(ctx.here, sweep=[work])
    native = run_stages(ctx.here, upto='anchors')
    native.pid0['Ada Lovelace']['dblp'] = ctx.pid0['Ada Lovelace']['dblp']
    native.dblp_persons = ctx.dblp_persons
    identity.hits(native)
    papers.lab_papers(native)
    rows = rows_of(native, 'Ada Lovelace')
    assert (work['title'] in rows) is admitted
    if admitted:
        assert rows[work['title']]['year'] == 2020
        assert rows[work['title']]['identity'] == 'reviewed_openalex_author_id'

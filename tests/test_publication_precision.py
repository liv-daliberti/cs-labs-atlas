"""Exact publisher dates keep their uncertainty and cannot widen appointments."""
from copy import deepcopy
import hashlib
import json
from types import SimpleNamespace

import pytest

from pihier import papers, publication_dates as D
from pihier.source_metadata import digest
from test_build_rules import SCHOOL, SWEEP, OVERRIDES, put, rows_of, run_stages, write_school

pytestmark = pytest.mark.usefixtures('layout')


@pytest.fixture
def publication(tmp_path, monkeypatch):
    monkeypatch.setattr(D.P, 'store', lambda school: tmp_path / 'stores' / school)
    work = deepcopy(SWEEP[0])
    work.update(publication_date='2020-01-01', publication_year=2020)
    names = [a['raw_author_name'] for a in work['authorships']]
    message = dict(DOI=work['doi'], type='journal-article', title=[work['title']],
                   author=[dict(given=n.rsplit(' ', 1)[0], family=n.rsplit(' ', 1)[1]) for n in names],
                   **{'published-online': {'date-parts': [[2020, 8]]}})
    review = dict(decision='correct_publication_date', match=dict(oa=work['id'], doi=work['doi']),
                  title=work['title'], previous_date=work['publication_date'], date='2020-08',
                  reviewed_by='source-worker', reviewed_on='2026-12-14',
                  why='The exact original publisher deposit establishes month precision only.',
                  work_sha256=digest(work))

    def install():
        raw = json.dumps(dict(status='ok', **{'message-type': 'work'}, message=message)).encode()
        sha = hashlib.sha256(raw).hexdigest()
        path = D.P.store(SCHOOL) / 'metadata/publication-date-sources' / (sha + '.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        review['source'] = dict(url='https://api.crossref.org/works/' + work['doi'].replace('/', '%2F'),
                                sha256=sha, source_file=sha + '.json', format='crossref_publication_precision_json',
                                http_status=200, captured='2026-12-14T20:00:00+00:00', date_field='published-online')
        put(tmp_path, 'publication-date-review.json').write_text(json.dumps(dict(version=1, school=SCHOOL, decisions=[review])))
        return path
    install()
    ctx = SimpleNamespace(school=SCHOOL, here=tmp_path)
    return ctx, work, review, message, install


@pytest.mark.parametrize('parts,date', [([2020], '2020'), ([2020, 8], '2020-08'), ([2020, 8, 26], '2020-08-26')])
def test_source_precision_and_original_work_are_preserved(publication, parts, date):
    ctx, work, review, message, install = publication
    message['published-online']['date-parts'] = [parts]
    review['date'] = date
    install()
    before = deepcopy(work)
    selected, proof = papers.venue_version_date(work, {}, ctx)
    assert selected == date and work == before
    assert proof['oa_date'] == '2020-01-01' and proof['work_sha256'] == digest(work)
    assert proof['source']['precision'] == {1: 'year', 2: 'month', 3: 'day'}[len(parts)]


@pytest.mark.parametrize('native,publisher', [('conference-paper', 'proceedings-article'),
                                            ('review', 'journal-article'), ('data-paper', 'journal-article')])
def test_date_evidence_does_not_retype_a_conference_or_other_paper(publication, native, publisher):
    ctx, work, review, message, install = publication
    work['type'] = native
    review['work_sha256'] = digest(work)
    message['type'] = publisher
    install()
    before = deepcopy(work)
    assert papers.venue_version_date(work, {}, ctx)[0] == '2020-08'
    assert work == before and work['type'] == native


def test_chapter_reprint_dating_cannot_be_overridden_by_a_new_issue_date(publication):
    ctx, work, review, message, install = publication
    work['type'] = 'book-chapter'
    review['work_sha256'] = digest(work)
    message['type'] = 'book-chapter'
    install()
    with pytest.raises(ValueError):
        papers.venue_version_date(work, {}, ctx)
    put(ctx.here, 'publication-date-review.json').unlink()
    work.update(publication_year=2024, publication_date='2024-01-01')
    clean = SimpleNamespace(school=SCHOOL, here=ctx.here)
    date, proof = papers.venue_version_date(work, {papers.norm_title(work['title']): (2018, 'conf/example')}, clean)
    assert date == '2018' and proof['venue_year'] == 2018


def test_corrected_month_cannot_keep_a_paper_after_departure(publication, monkeypatch):
    import test_build_rules as fixture
    _, work, _, _, _ = publication
    overrides = deepcopy(OVERRIDES)
    overrides[SCHOOL]['Ada Lovelace']['periods'][0]['end'] = '2020-07-31'
    monkeypatch.setattr(fixture, 'OVERRIDES', overrides)
    write_school(fixture_root := publication[0].here, sweep=[work])
    assert 'Learning to Compute' not in rows_of(run_stages(fixture_root), 'Ada Lovelace')


def test_month_precision_retains_both_sides_of_a_departure_boundary(publication):
    from pihier.periods import contains, datebounds
    ctx, work, _, _, _ = publication
    date, _ = papers.venue_version_date(work, {}, ctx)
    assert datebounds(date) == ('2020-08-01', '2020-08-31')
    assert contains('2016', '2020-08-15', date) == 'boundary_unresolved'


def test_emitted_month_and_provenance_conform_to_native_schema(publication, monkeypatch):
    from pathlib import Path
    import provenance
    import schema_check
    from pihier import build
    ctx, work, _, _, _ = publication
    write_school(ctx.here, sweep=[work])
    built = run_stages(ctx.here)
    row = rows_of(built, 'Ada Lovelace')['Learning to Compute']
    schema = json.loads((Path(__file__).resolve().parents[1] / 'schemas/lab_papers.schema.json').read_text())
    assert row['date'] == '2020-08'
    built.out = ctx.here / 'out'
    built.out.mkdir()
    monkeypatch.setattr(provenance, 'block', lambda school: {})
    build.write(built)
    assert schema_check.validate_file(built.out / 'lab_papers.jsonl.gz', schema) == []


@pytest.mark.parametrize('failure', ['invent_day', 'created', 'accepted', 'different_year', 'wrong_doi',
                                    'wrong_title', 'wrong_author', 'changed_index', 'source_bytes',
                                    'path', 'status', 'missing', 'ignores_online', 'invalid_month'])
def test_bad_or_unbound_publication_proof_stops_the_build(publication, failure):
    ctx, work, review, message, install = publication
    if failure == 'invent_day': review['date'] = '2020-08-01'
    elif failure in {'created', 'accepted'}:
        message[failure] = message.pop('published-online'); review['source']['date_field'] = failure
    elif failure == 'different_year':
        review['date'] = '2021-08'; message['published-online']['date-parts'] = [[2021, 8]]
    elif failure == 'wrong_doi': message['DOI'] = '10.1/other'
    elif failure == 'wrong_title': message['title'] = ['Another paper']
    elif failure == 'wrong_author': message['author'][-1]['family'] = 'Namesake'
    elif failure == 'changed_index': work['authorships'][0]['raw_author_name'] = 'Other Author'
    elif failure == 'invalid_month': message['published-online']['date-parts'] = [[2020, 13]]
    path = install()
    if failure in {'created', 'accepted'}: review['source']['date_field'] = failure
    elif failure == 'source_bytes': path.write_bytes(path.read_bytes() + b' ')
    elif failure == 'path': review['source']['source_file'] = '../elsewhere.json'
    elif failure == 'status': review['source']['http_status'] = 403
    elif failure == 'missing': path.unlink()
    elif failure == 'ignores_online':
        message['published-print'] = message['published-online']; install()
        review['source']['date_field'] = 'published-print'
    put(ctx.here, 'publication-date-review.json').write_text(json.dumps(dict(version=1, school=SCHOOL, decisions=[review])))
    with pytest.raises((ValueError, KeyError)):
        papers.venue_version_date(work, {}, ctx)

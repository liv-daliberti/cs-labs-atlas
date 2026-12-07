"""An owned citation selects its credited byline, without creating global aliases."""
import collections
import copy
import gzip
import json

import pytest

import test_build_rules as T
from pihier import identity
from pihier.common import norm_title
from test_author_id_name_conflicts import context


TITLE = 'Transfer metric learning for distribution alignment of imbalanced classes'
PI = '李柠'


@pytest.fixture(autouse=True)
def fresh_dump_cache(monkeypatch):
    monkeypatch.setattr(identity, 'DUMP_PERSONS', None)


def citation(**changes):
    return dict(title=TITLE, year=2025, url='https://example.edu/ning', sha256=T.SHA,
                quote=f'Yan M., Jiang N., Li N. {TITLE}', credited_name_as_listed='Li N', **changes)


def owned_review():
    return dict(source_owned_publication_review=dict(
        decision='owned_per_work_only', reviewed_by='fixture-independent-reviewer', reviewed_on='2026-12-06',
        evidence=[T.src(f'{PI}: personally credited publications')]))


def prepare_context(tmp_path, row=None, review=None):
    ctx = context(tmp_path, [PI])
    ctx.ov = {PI: owned_review() if review is None else review}
    ctx.own_list = collections.defaultdict(dict, {PI: {norm_title(TITLE): 2025}})
    ctx.dblp_doi = collections.defaultdict(set)
    ctx.dblp_title = collections.defaultdict(dict)
    ctx.verified = collections.defaultdict(set)
    ctx.lab_page = collections.defaultdict(list)
    ctx.advisee_names = {}
    ctx.owned_work_credits = identity.owned_work_credit_index(ctx, {PI: [row or citation()]})
    return ctx


@pytest.mark.usefixtures('layout')
def test_exact_credit_selects_only_one_author_and_does_not_anchor_the_cluster(tmp_path, monkeypatch):
    ctx = prepare_context(tmp_path)
    own = T.work('W1', TITLE, 2025, [T.au('Mi Yan', 'A2'), T.au('Ning Li', 'A1'), T.au('Na Jiang', 'A3')])
    other = T.work('W2', 'Another unreviewed work by the same provider author', 2025, [T.au('Ning Li', 'A1')])
    monkeypatch.setattr(identity, 'sweep_works', lambda *args: iter([own, other]))
    identity.hits(ctx)
    assert [(h[1]['id'], h[2]['raw_author_name'], h[4]) for h in ctx.hits] == [
        (own['id'], 'Ning Li', 'pi_institutional_publication_list')]
    assert ctx.pis[0]['names'] == [PI]
    assert not ctx.nm[PI].match('Ning Li')
    assert not ctx.anchored[PI]


@pytest.mark.usefixtures('layout')
def test_two_compatible_initialled_authors_are_not_resolved_by_title(tmp_path, monkeypatch):
    ctx = prepare_context(tmp_path)
    work = T.work('W1', TITLE, 2025, [T.au('Ning Li', 'A1'), T.au('Na Li', 'A2')])
    monkeypatch.setattr(identity, 'sweep_works', lambda *args: iter([work]))
    identity.hits(ctx)
    assert not ctx.hits
    assert ctx.n['owned_work_ambiguous_credited_byline'] == 1


@pytest.mark.parametrize('same_id,same_name,same_affiliation,accepted', [
    (True, True, True, True), (True, False, True, False),
    (False, True, True, False), (True, True, False, False),
])
@pytest.mark.usefixtures('layout')
def test_duplicate_provider_rows_need_identical_name_identity_and_affiliation_facts(
        tmp_path, monkeypatch, same_id, same_name, same_affiliation, accepted):
    ctx = prepare_context(tmp_path)
    first = T.au('Ning Li', 'A1', pos='middle')
    second = T.au('Ning Li' if same_name else 'Na Li', 'A1' if same_id else 'A2', pos='last')
    first['is_corresponding'] = True
    second['is_corresponding'] = False
    if not same_affiliation:
        second['raw_affiliation_strings'] = ['Another University']
    work = T.work('W1', TITLE, 2025, [first, second])
    monkeypatch.setattr(identity, 'sweep_works', lambda *args: iter([work]))
    identity.hits(ctx)
    assert bool(ctx.hits) is accepted
    if accepted:
        assert len(ctx.hits) == 1 and ctx.hits[0][2] is first
        assert ctx.n['owned_work_duplicate_authorship_rows'] == 1
    assert not ctx.anchored[PI]


@pytest.mark.parametrize('change', ['unreviewed', 'unquoted_credit', 'two_initials', 'doi', 'year', 'held', 'nontext_quote', 'nontext_title'])
@pytest.mark.usefixtures('layout')
def test_missing_or_conflicting_work_identity_cannot_make_a_candidate(tmp_path, monkeypatch, change):
    row = citation()
    review = owned_review()
    if change == 'unreviewed':
        review = {}
    elif change == 'unquoted_credit':
        row['credited_name_as_listed'] = 'Ning Li'
    elif change == 'two_initials':
        row.update(credited_name_as_listed='N L', quote=f'N L {TITLE}')
    elif change == 'nontext_quote':
        row['quote'] = ['Li N', TITLE]
    elif change == 'nontext_title':
        row['title'] = [TITLE]
    elif change == 'doi':
        row['doi'] = '10.1234/another-edition'
    elif change == 'year':
        row['year'] = 2020
    ctx = prepare_context(tmp_path, row, review)
    if change == 'held':
        ctx.pis[0]['identityHold'] = {'status': 'reviewed_no_identity'}
    work = T.work('W1', TITLE, 2025, [T.au('Ning Li', 'A1')], doi='10.1234/owned-edition')
    monkeypatch.setattr(identity, 'sweep_works', lambda *args: iter([work]))
    identity.hits(ctx)
    assert not ctx.hits
    assert not ctx.anchored[PI]


@pytest.mark.usefixtures('layout')
def test_native_keeps_date_school_and_genre_checks_after_scoped_name_ingress(tmp_path):
    own = T.work('W1', TITLE, 2025, [T.au('Ning Li', 'A88'), T.au('Mi Yan', 'A89')])
    old = T.work('W2', TITLE, 2024, [T.au('Ning Li', 'A88')])
    foreign = T.work('W3', TITLE, 2025, [T.au('Ning Li', 'A88', school=False, raw=['Another University'])])
    dataset = T.work('W4', TITLE, 2025, [T.au('Ning Li', 'A88')], typ='dataset')
    unowned = T.work('W5', 'Unreviewed title under the same provider ID', 2025, [T.au('Ning Li', 'A88')])
    T.write_school(tmp_path, [own, old, foreign, dataset, unowned])
    census = copy.deepcopy(T.CENSUS)
    census[0]['name'] = PI
    T.put(tmp_path, 'census-faculty.json').write_text(json.dumps(census))
    collection = json.loads(gzip.decompress(T.put(tmp_path, 'collection.json.gz').read_bytes()))
    for person in collection['people']:
        if person['id'] == census[0]['collection_person_id']:
            person['name'] = PI
    T.put(tmp_path, 'collection.json.gz').write_bytes(gzip.compress(json.dumps(collection).encode()))
    overrides = copy.deepcopy(T.OVERRIDES)
    overrides[T.SCHOOL].pop('Ada Lovelace')
    overrides[T.SCHOOL][PI] = dict(owned_review(), periods=[dict(
        id='fixture-owned-role-2025', start='2025-01-01', end='2025-12-31',
        evidence=[T.src(f'{PI} professor during 2025')])])
    T.put(tmp_path, 'census-overrides.json', None).write_text(json.dumps(overrides))
    T.put(tmp_path, 'pi-publication-lists.json').write_text(json.dumps({PI: [citation()]}))
    ctx = T.run_stages(tmp_path, upto='papers')
    assert [r['oa'] for r in ctx.rows if r['pi'] == PI] == [own['id']]
    assert ctx.pid0[PI]['names'] == [PI]
    assert not ctx.pid0[PI]['dblp'] and not ctx.pid0[PI]['orcid']
    assert not ctx.anchored[PI]

"""A reviewed faculty split survives later spelling and native grouping."""
from collections import Counter
from itertools import permutations
import json

import pytest

import census_build as C
from pihier.census import merge_census_rows


def faculty(name, identity=None, **fields):
    row = dict(name=name, is_pi=True, **fields)
    if identity is not None:
        row['reviewed_profile_name'] = identity
    return row


def groups(rows, reviews=()):
    return merge_census_rows(rows, {}, Counter(), reviews)[0]


def test_conflicting_unqualified_given_name_parts_do_not_merge():
    assert len(groups([faculty('Min H. Kim'), faculty('Min-Soo Kim')])) == 2


@pytest.mark.parametrize('qualified_other', [False, True])
def test_reviewed_people_do_not_remerge_by_shared_first_name(qualified_other):
    rows = [faculty('Min H. Kim', '김민혁'),
            faculty('Min-Soo Kim', '김민수' if qualified_other else None)]
    for ordered in permutations(rows):
        assert len(groups(ordered)) == 2


def test_unqualified_lookalike_cannot_bridge_two_reviewed_people():
    rows = [faculty('Min H. Kim', '김민혁'), faculty('Min J. Kim'),
            faculty('Min-Soo Kim', '김민수')]
    for ordered in permutations(rows):
        assert len(groups(ordered)) == 3


def test_same_reviewed_identity_joins_legitimate_spelling_variants():
    rows = [faculty('Min H. Kim', '김민혁'), faculty('김민혁', '김민혁')]
    for ordered in permutations(rows):
        assert len(groups(ordered)) == 1


def test_strong_identifier_bridge_cannot_hide_conflicting_source_identities():
    rows = [faculty('Min H. Kim', '김민혁', dblp=['pid-a']),
            faculty('An Unqualified Alias', dblp=['pid-a', 'pid-b']),
            faculty('Min-Soo Kim', '김민수', dblp=['pid-b'])]
    for ordered in permutations(rows):
        with pytest.raises(ValueError, match='Conflicting source-reviewed census identities'):
            groups(ordered)


@pytest.mark.parametrize('anchor', ['dblp', 'collection_person_id', 'name'])
def test_shared_strong_anchors_between_distinct_reviewed_people_fail_closed(anchor):
    rows = [faculty('Min H. Kim', '김민혁'), faculty('Min-Soo Kim', '김민수')]
    for row in rows:
        row[anchor] = ['same-pid'] if anchor == 'dblp' else 'Same Name' if anchor == 'name' else 'same-person'
    for ordered in permutations(rows):
        with pytest.raises(ValueError, match='Conflicting source-reviewed census identities'):
            groups(ordered)


def test_strong_variant_keeps_qualified_primary_name_even_if_seen_later():
    rows = [faculty('An Earlier Alias', dblp=['same-pid']),
            faculty('Min H. Kim', '김민혁', dblp=['same-pid'])]
    for ordered in permutations(rows):
        result = groups(ordered)
        assert len(result) == 1
        assert next(iter(result.values()))[0]['name'] == 'Min H. Kim'


@pytest.mark.parametrize('qualifier', ['(B)', '[Imaging]'])
def test_source_reviewed_canonical_qualifier_preserves_namesakes(qualifier):
    names = ['Sungjoon Choi', 'SungJoon Choi' + qualifier]
    rows = [faculty(name, name, collection_person_id='person-' + str(i))
            for i, name in enumerate(names)]
    for ordered in permutations(rows):
        result = groups(ordered)
        assert len(result) == 2
        assert {tuple(row['name'] for row in group) for group in result.values()} == {(name,) for name in names}


@pytest.mark.parametrize('anchor', ['dblp', 'collection_person_id'])
def test_canonical_qualifier_does_not_override_shared_person_identifiers(anchor):
    rows = [faculty(name, name) for name in ['Sungjoon Choi', 'SungJoon Choi(B)']]
    for row in rows:
        row[anchor] = ['same-pid'] if anchor == 'dblp' else 'same-person'
    for ordered in permutations(rows):
        with pytest.raises(ValueError, match='Conflicting source-reviewed census identities'):
            groups(ordered)


def test_unreviewed_parenthetical_unit_labels_keep_existing_grouping():
    rows = [faculty('Sungjoon Choi'), faculty('Sungjoon Choi (Computing)')]
    assert len(groups(rows)) == 1


def test_explicit_reviewed_merge_keeps_its_canonical_authority():
    rows = [faculty('Jessy Li', 'Jessy Li'), faculty('Junyi Jessy Li', 'Junyi Jessy Li')]
    review = dict(canonical='Junyi Jessy Li', aliases=['Jessy Li'], reviewed_by='independent-reviewer',
                  why='The original biography explicitly identifies both names as one person.',
                  evidence=[dict(url='https://university.example/faculty', sha256='a' * 64,
                                 quote='Junyi Jessy Li, also known as Jessy Li')])
    for ordered in permutations(rows):
        result = groups(ordered, [review])
        assert len(result) == 1
        assert next(iter(result.values()))[0]['name'] == 'Junyi Jessy Li'


def test_explicit_merge_carries_all_already_qualified_spelling_variants():
    rows = [faculty('Jessy Li', 'Jessy Li'), faculty('Junyi Jessy Li', 'Junyi Jessy Li'),
            faculty('J. Li', 'Jessy Li')]
    review = dict(canonical='Junyi Jessy Li', aliases=['Jessy Li'], reviewed_by='independent-reviewer',
                  why='The original biography explicitly identifies both names as one person.',
                  evidence=[dict(url='https://university.example/faculty', sha256='a' * 64,
                                 quote='Junyi Jessy Li, also known as Jessy Li')])
    for ordered in permutations(rows):
        result = groups(ordered, [review])
        assert len(result) == 1
        assert next(iter(result.values()))[0]['name'] == 'Junyi Jessy Li'


def test_conflicting_explicit_merges_cannot_partition_one_qualified_identity():
    rows = [faculty('First Alias', 'One Person'), faculty('Second Alias', 'One Person'),
            faculty('First Canonical'), faculty('Second Canonical')]
    reviews = [dict(canonical=name + ' Canonical', aliases=[name + ' Alias'],
                    reviewed_by='independent-reviewer', why='Explicit source review',
                    evidence=[dict(url='https://university.example/faculty', sha256='a' * 64,
                                   quote='Original name')]) for name in ('First', 'Second')]
    for ordered in permutations(rows):
        with pytest.raises(ValueError, match='Conflicting explicit merges for one source-reviewed census identity'):
            groups(ordered, reviews)


@pytest.mark.parametrize('identity', ['', [], 7])
def test_malformed_qualification_is_not_silently_ignored(identity):
    with pytest.raises(ValueError, match='Invalid source-reviewed census identity'):
        groups([faculty('Min H. Kim', identity)])


def test_generated_census_carries_source_identity_through_romanization(tmp_path, monkeypatch):
    def path(name, school=None):
        return tmp_path / (school or 'shared') / name

    def writable(name, school=None):
        target = path(name, school)
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    monkeypatch.setattr(C.P, 'data', path)
    monkeypatch.setattr(C.P, 'data_w', writable)
    cfg = dict(name='Example University', window=[2016, 2026],
               census=dict(profile_id_pattern=r'idx=(\d+)'),
               departments=[dict(code='CS', coverage='full')])
    monkeypatch.setattr(C.S, 'get', lambda school: cfg)
    # The source validator is covered separately; these are its qualified rows.
    monkeypatch.setattr(C, 'reviewed_profile_names', lambda school, rows: rows)
    monkeypatch.setattr(C, 'reviewed_romanization', lambda school: {
        '460': dict(status='page_stated', name_latin='Min H. Kim',
                    evidence=dict(quote='Min H. Kim'))})
    base = dict(observed='20260101000000', year=2026, half='H1', dept='CS', rank='ladder',
                titles=['Professor'], dept_title=['Professor'], kind='main', slot='regular',
                homepage=None, capture_url='https://university.example/faculty',
                sha256='a' * 64, quote='Original faculty card')
    rows = [dict(base, name='김민혁', reviewed_profile_name='김민혁',
                 profile='https://university.example/people/view?idx=460'),
            dict(base, name='Min-Soo Kim', reviewed_profile_name='Min-Soo Kim',
                 profile='https://university.example/people/view?idx=600')]
    writable('rows.json', 'test').write_text(json.dumps(rows))
    C.main('test')
    native = json.loads(path('census-faculty.json', 'test').read_text())['faculty']
    assert {row['name']: row['reviewed_profile_name'] for row in native} == {
        'Min H. Kim': '김민혁', 'Min-Soo Kim': 'Min-Soo Kim'}
    assert len(groups(native)) == 2


@pytest.mark.parametrize('cjk_first', [False, True])
def test_cjk_guard_is_per_person_and_keeps_latin_nickname_grouping(cjk_first):
    from collections import Counter
    from pihier.census import merge_census_rows

    latin = [dict(name=name, is_pi=True, dblp=[]) for name in ('Bob Scientist', 'Robert Scientist')]
    cjk = [dict(name='Yu Zhang [' + unit + ']', actual_name='张宇', is_pi=True, dblp=[], profile_url=url)
           for unit, url in [('Computing', 'https://example.edu/first'), ('Security', 'https://example.edu/second')]]
    rows = cjk + latin if cjk_first else latin + cjk
    grouped, nicknames = merge_census_rows(rows, {}, Counter())
    assert len(grouped) == 3
    assert len(nicknames) == 1 and set(nicknames[0]) == {'Bob Scientist', 'Robert Scientist'}
    assert all(sum(r.get('actual_name') == '张宇' for r in group) <= 1 for group in grouped.values())

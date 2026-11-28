"""Strict charters require a person identifier even when name-only records carry school signals."""
import collections

import pytest

from pihier import identity


@pytest.mark.parametrize('name', ['Moonzoo Kim', 'Sebastian Wiederrecht'])
@pytest.mark.parametrize('signal', ['affiliation', 'homepage', 'colleagues'])
def test_strict_dump_fallback_never_infers_person_or_orcid(name, signal):
    pi = dict(pi=name, names=[name], dblp=[], orcid=[])
    colleague = dict(pi='Known Colleague', names=['Known Colleague'], dblp=['p/known'], orcid=[])
    pubs = [dict(title=f'Distinct paper {i}', year=2020+i, dois=[f'10.1/{i}'],
                 authors=[[name, None], ['Known Colleague', None]]) for i in range(3)]
    person = dict(names=[name], affiliations=['KAIST'] if signal == 'affiliation' else [],
                  urls=['https://cs.kaist.ac.kr/people/faculty'] if signal == 'homepage' else [],
                  orcid=['0000-0001-2345-6789'], pubs=pubs if signal == 'colleagues' else pubs[:1])
    dump = dict(persons={'p/candidate': person, 'p/known': dict(names=['Known Colleague'], pubs=[])},
                by_name={' '.join(identity.toks(name)): ['p/candidate']})
    dois, titles = collections.defaultdict(set), collections.defaultdict(dict)
    identity.apply_dump([pi, colleague], dump, dois, titles, collections.Counter(), school='kaist')
    assert pi['dblp'] == [] and pi['orcid'] == []
    assert pi['dblpHeld'][0]['pid'] == 'p/candidate'
    assert not dois[name] and not titles[name]


def test_strict_cached_inference_cannot_rebind_and_discards_only_inferred_anchors():
    name = 'Moonzoo Kim'
    pi = dict(pi=name, names=[name], dblp=['p/candidate'], orcid=[],
              dblpBasis='unique DBLP person of that exact name among the cached publication co-authors')
    person = dict(names=[name], affiliations=['KAIST'], urls=[],
                  orcid=['0000-0001-2345-6789'], pubs=[dict(title='Candidate paper', year=2020, dois=['10.1/candidate'])])
    dump = dict(persons={'p/candidate': person}, by_name={'moonzoo kim': ['p/candidate']})
    dois = collections.defaultdict(set, {name: {'10.1/old'}})
    titles = collections.defaultdict(dict, {name: {'old title': 2019}})
    counts = collections.Counter()
    identity.apply_dump([pi], dump, dois, titles, counts, school='kaist')
    assert pi['dblp'] == [] and pi['orcid'] == [] and 'dblpBasis' not in pi
    assert not dois[name] and not titles[name]
    assert counts['dblp_name_only_held'] == 1


def test_strict_explicit_person_identifier_retains_its_publications_and_orcid():
    name = 'Moonzoo Kim'
    pi = dict(pi=name, names=[name], dblp=['p/owned'], orcid=[])
    person = dict(names=[name], affiliations=[], urls=[], orcid=['0000-0001-2345-6789'],
                  pubs=[dict(title='Owned paper', year=2020, dois=['10.1/owned'])])
    dump = dict(persons={'p/owned': person}, by_name={'moonzoo kim': ['p/owned']})
    dois, titles = collections.defaultdict(set), collections.defaultdict(dict)
    identity.apply_dump([pi], dump, dois, titles, collections.Counter(), school='kaist')
    assert pi['dblp'] == ['p/owned'] and pi['orcid'] == ['0000-0001-2345-6789']
    assert dois[name] == {'10.1/owned'} and len(titles[name]) == 1
    assert set(titles[name].values()) == {2020}


def test_default_school_recovers_real_person_after_old_cached_candidate_is_held():
    name = 'Rajeev Ram'
    pi = dict(pi=name, names=[name], dblp=['p/old'], orcid=[],
              dblpBasis='unique DBLP person of that exact name among the cached publication co-authors')
    real = dict(names=[name], affiliations=['Massachusetts Institute of Technology'], urls=[],
                orcid=['0000-0001-2345-6789'], pubs=[dict(title='Owned paper', year=2020, dois=['10.1/owned'])])
    dump = dict(persons={'p/real': real}, by_name={'rajeev ram': ['p/real']})
    dois = collections.defaultdict(set, {name: {'10.1/old'}})
    titles = collections.defaultdict(dict, {name: {'old title': 2019}})
    identity.apply_dump([pi], dump, dois, titles, collections.Counter(), school='mit')
    assert pi['dblp'] == ['p/real'] and pi['dblpHeld'][0]['pid'] == 'p/old'
    assert dois[name] == {'10.1/owned'} and set(titles[name].values()) == {2020}


def test_default_school_keeps_ordinary_unique_school_signal_fallback():
    name = 'Rajeev Ram'
    pi = dict(pi=name, names=[name], dblp=[], orcid=[])
    real = dict(names=[name], affiliations=['Massachusetts Institute of Technology'], urls=[], pubs=[])
    dump = dict(persons={'p/real': real}, by_name={'rajeev ram': ['p/real']})
    identity.apply_dump([pi], dump, collections.defaultdict(set), collections.defaultdict(dict),
                        collections.Counter(), school='mit')
    assert pi['dblp'] == ['p/real'] and pi['dblpSignal']['kind'] == 'affiliation'

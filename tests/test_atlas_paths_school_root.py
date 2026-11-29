"""root=CODE in the 'school' placement resolves like no root (2026-11-29): the builder passes root=HERE (= CODE) to many reads, and after the
2026-11-26 cutover each named <CODE>/schools/<school>/..., where only the charters live, so the build preflight refused every school on main."""
from pathlib import Path

import atlas_paths as P


def test_root_equal_to_code_resolves_like_no_root_in_the_school_placement(monkeypatch):
    monkeypatch.setenv('CS_ATLAS_DATA_LAYOUT', 'school')
    for name in ('census-faculty.json', 'pis.json', 'census-name-aliases.json', 'lab_papers.jsonl.gz'):
        assert P.data(name, 'mit', root=P.CODE) == P.data(name, 'mit')
        assert P.data(name, 'mit', root=str(P.CODE)) == P.data(name, 'mit')
    assert P.school_part('mit', 'derived', root=P.CODE) == P.school_part('mit', 'derived')
    assert not str(P.data('census-faculty.json', 'mit', root=P.CODE)).startswith(str(Path(P.CODE) / 'schools' / 'mit'))


def test_any_other_root_keeps_its_meaning(monkeypatch, tmp_path):
    monkeypatch.setenv('CS_ATLAS_DATA_LAYOUT', 'school')
    assert P.data('pis.json', 'mit', root=tmp_path) == tmp_path / 'schools/mit/derived/pis.json'
    assert P.school_part('mit', 'derived', root=tmp_path) == tmp_path / 'schools/mit/derived'
    assert P.data('pis.json', 'mit', root='/r') == Path('/r/schools/mit/derived/pis.json')


def test_split_placement_is_unchanged(monkeypatch):
    monkeypatch.setenv('CS_ATLAS_DATA_LAYOUT', 'split')
    assert P.data('pis.json', 'mit', root=P.CODE) == Path(P.CODE) / 'hierarchy/mit/derived/pis.json'

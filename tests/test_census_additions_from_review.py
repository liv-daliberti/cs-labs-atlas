"""Accepted CS-related decisions without a census row become census-additions rows (VT, 2026-11-18)."""
import json

import census_additions_from_review as A


def ev(q='A B Professor', unit='ECE'):
    return dict(unit=unit, url='https://x.edu/ab', sha256='a' * 64, observed='20261110', quote=q, ladder=True)


def test_missing_adds_only_accepted_ladder_people_not_in_census(tmp_path, monkeypatch):
    census = [dict(name='Thomas Hou', aliases=[], is_pi=False)]
    review = dict(decisions=[
        dict(name='A B', aliases=['Ab'], decision='accepted', faculty_evidence=[ev()], cs_basis=dict(dblp=['https://dblp.org/pid/1/2'], dblp_window=9), years_listed=[2026]),
        dict(name='Walid Saad', aliases=[], decision='accepted', faculty_evidence=[ev()], cs_basis={}),
        dict(name='Y. Thomas Hou 0001', aliases=['Thomas Hou'], decision='accepted', faculty_evidence=[ev()], cs_basis={}),
        dict(name='C D', aliases=[], decision='research_or_other_rank', faculty_evidence=[ev()]),
        dict(name='E F', aliases=[], decision='accepted', faculty_evidence=[dict(ev(), ladder=False)]),
    ])
    (tmp_path / 'census-faculty.json').write_text(json.dumps(dict(faculty=census + [dict(name='Walid Saad 0001', aliases=['Walid Saad'])])))
    (tmp_path / 'cs-related-review.json').write_text(json.dumps(review))
    monkeypatch.setattr(A.P, 'data', lambda name, key=None, *a, **k: tmp_path / name)
    out = A.missing('vt', '20261118')
    assert [e['name'] for e in out] == ['A B']
    e = out[0]
    assert e['is_pi'] and e['collection_person_id'] == 'vt_fac_a-b' and e['dblp'] == ['https://dblp.org/pid/1/2']
    assert e['pi_basis']['kind'] == 'ladder_faculty' and e['sources'][0]['kind'] == 'unit_listing:ECE'


def test_fallback_preserves_strict_identity_holds_and_only_qualifying_years(monkeypatch):
    monkeypatch.setattr(A.S, 'get', lambda school: {'identity': {'name_only': 'propose', 'common_surnames': ['kim']}})
    row = dict(name='Avery Kim', aliases=[], cs_basis={'dblp': ['https://dblp.org/pid/1']}, years_listed=[2018, 2026],
        faculty_evidence=[dict(ev(), observed='20180101'), dict(ev(), observed='20260101', ladder=False)])
    result = A.entry(row, 'sample', '20261129')
    assert result['dblp'] == []
    assert result['years_listed'] == [2018]
    assert result['pi_basis']['cs_related']['dblp'] == ['https://dblp.org/pid/1']


def test_fallback_keeps_distinct_literal_names_and_native_person_ids(monkeypatch):
    monkeypatch.setattr(A.S, 'get', lambda school: {})
    rows = [A.entry(dict(name=name, faculty_evidence=[ev()], cs_basis={}), 'sample', '20261129')
            for name in ['김예시', '박예시']]
    assert A.norm('김예시') != A.norm('박예시')
    assert len({r['collection_person_id'] for r in rows}) == 2
    assert all(r['collection_person_id'].startswith('sample_fac_name-') for r in rows)

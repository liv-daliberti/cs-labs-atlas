"""A later archive capture never changes a dated document's actual role year."""
import copy

import period_proofs as PP
import census_overrides as CO


def test_document_year_is_not_replaced_by_capture_year(monkeypatch):
    proof = dict(url='source', sha256='a' * 64, quote='Professor in a dated 2016 document',
                 observed='2020-06-16', supported_role_year=2016)
    monkeypatch.setattr(CO, 'section', lambda *a, **kw: {'Example Faculty': dict(year_proofs=[proof])})
    census = [dict(name='Example Faculty', sources=[], years_listed=[])]
    PP.merge_year_proofs(census, 'test')
    assert census[0]['years_listed'] == [2016]
    assert census[0]['sources'] == [proof] and proof['observed'] == '2020-06-16'


def test_a_rejected_observation_does_not_hide_an_independent_same_year_proof(monkeypatch):
    invalid = dict(url='future', sha256='a' * 64, quote='Incoming professor',
                   observed='2026-04-02', appointment_role_proven=False)
    valid = dict(url='current', sha256='b' * 64, quote='Current professor', observed='2026-12-02')
    monkeypatch.setattr(CO, 'section', lambda *a, **kw: {'Example Faculty': dict(year_proofs=[valid])})
    census = [dict(name='Example Faculty', sources=[copy.deepcopy(invalid)], years_listed=[])]
    PP.merge_year_proofs(census, 'test')
    assert census[0]['years_listed'] == [2026]
    assert census[0]['sources'] == [invalid, valid]


def test_same_year_reviewed_replacement_precedes_but_retains_older_history(monkeypatch):
    old = dict(url='unavailable', sha256='a' * 64, quote='Example Faculty Professor', observed='20160408')
    valid = dict(url='available', sha256='b' * 64, quote='Example Faculty Professor', observed='20161009',
                 appointment_witness_priority='reviewed_replacement')
    monkeypatch.setattr(CO, 'section', lambda *a, **kw: {'Example Faculty': dict(year_proofs=[valid])})
    census = [dict(name='Example Faculty', sources=[old], years_listed=[2016])]
    PP.merge_year_proofs(census, 'test')
    assert census[0]['sources'] == [valid, old]
    assert census[0]['years_listed'] == [2016]


def test_separate_valid_later_point_restores_semantic_rank_in_its_actual_year(monkeypatch):
    proof = dict(url='current', sha256='b' * 64, quote='Example Faculty Assistant Professor', observed='20261202',
                 rank='ladder', appointment_witness_priority='reviewed_replacement')
    monkeypatch.setattr(CO, 'section', lambda *a, **kw: {'Example Faculty': dict(year_proofs=[proof])})
    census = [dict(name='Example Faculty', sources=[], years_listed=[], rank='other', ranks_by_year={'2026': ['other']})]
    PP.merge_year_proofs(census, 'test')
    assert census[0]['rank'] == 'ladder' and census[0]['ranks_by_year']['2026'] == ['ladder', 'other']


def test_historical_professor_document_does_not_relabel_current_emeritus(monkeypatch):
    proof = dict(url='memo', sha256='b' * 64, quote='Historical active professor in 2016',
                 observed='2020-06-16', supported_role_year=2016, rank='ladder')
    monkeypatch.setattr(CO, 'section', lambda *a, **kw: {'Example Faculty': dict(year_proofs=[proof])})
    census = [dict(name='Example Faculty', sources=[], years_listed=[2026], rank='emeritus', ranks_by_year={'2026': ['emeritus']})]
    PP.merge_year_proofs(census, 'test')
    assert census[0]['rank'] == 'emeritus' and census[0]['years_listed'] == [2016, 2026]
    assert census[0]['ranks_by_year'] == {'2016': ['ladder'], '2026': ['emeritus']}

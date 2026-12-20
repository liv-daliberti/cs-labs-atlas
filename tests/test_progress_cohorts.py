import pytest

import progress_cohorts as C
import progress_reconcile as R


def test_known_empty_paper_set_earns_zero_copy_credit_without_division_by_zero():
    row = {'gates': {str(i): {'gate': 'pass'} for i in range(10)}, 'stage3_done': 1, 'stage3_total': 1}
    school = {'counts': {'labs': 1, 'papers': 0, 'labsWithoutQualifyingStudents': 1, 'labsWithPapers': 0}}
    result = R.score(row, school, {'coverage': 'complete', 'confirmed': 0}, [])
    assert result['value'] == 40
    assert result['components']['copies'] == 0
    assert result['status'] == 'provisional'
    assert 'zero verified completion credit' in result['reasons'][0]


def test_exact_doi_copy_keeps_copy_version_and_publication_year_separate():
    paper = {'w': 'exact-native-key', 'doi': '10.1/paper', 'y': 2024}
    inventory = {'summary': {'school': 'example', 'counted_at': '2026-12-19T00:00:00Z'},
                 'papers': {'exact-native-key': {'status': 'downloaded', 'doi': 'https://doi.org/10.1/PAPER', 'year': 2023}}}
    assert not R.compatible(paper, inventory['papers']['exact-native-key'])
    result = R.reconcile_copies('example', [paper], inventory)
    assert result['confirmed'] == 1
    assert result['positiveRecords']['exact-native-key']['year'] == 2024
    assert result['positiveRecords']['exact-native-key']['copyVersionYear'] == 2023
    assert result['identityConflicts'] == 0


def test_different_doi_or_unanchored_year_conflicts_stay_held():
    paper = {'doi': '10.1/a', 'y': 2024}
    assert not R.copy_compatible(paper, {'doi': '10.1/b', 'year': 2024})
    assert not R.copy_compatible({'y': 2024}, {'year': 2023})


def test_copy_capture_refuses_a_changed_source_and_preserves_original(tmp_path):
    source, target = tmp_path / 'original.json', tmp_path / 'capture.json'
    source.write_bytes(b'original')
    metadata = C.copy_checked(source, target, R.P.digest(b'original'))
    assert target.read_bytes() == source.read_bytes() == b'original'
    assert metadata['bytes'] == 8
    with pytest.raises(ValueError, match='differs from its receipt'):
        C.copy_checked(source, target, '0' * 64)
    assert target.read_bytes() == b'original'

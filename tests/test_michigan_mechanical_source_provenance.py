"""Mechanical proof lookup follows sealed declarations without replacing source bytes."""
import collections
import hashlib
import json
from pathlib import Path
import runpy

import pytest


CHECKER = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            'reports/schools/michigan-stage5-close-20261209/check_new_identifier_claims.py'))


def write(path, value):
    path.write_text(json.dumps(value))
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


@pytest.fixture
def packet(tmp_path):
    raw = tmp_path / 'named-primary-source.html'
    raw.write_bytes(b'<p>Actual faculty career source</p>')
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    originals = write(tmp_path / 'originals.json', [dict(sha256=digest, original=str(raw))])
    review = write(tmp_path / 'signed-review.json',
                   dict(verdict='pass', source_original_verification=dict(receipt=originals['path'], sha256=originals['sha256'])))
    plan = write(tmp_path / 'approved-plan.json', dict(operative_source_review=review))
    board = write(tmp_path / 'repair-board.json', dict(source_plan=plan, receipts=[],
                  independent_source_review=dict(receipts={'B': review})))
    return tmp_path, dict(repair_board_sha256=board['sha256'], canonical_inputs={}), raw, digest


def load(packet):
    folder, seal, _, _ = packet
    docs = CHECKER['sealed_source_documents'](folder, seal)
    declared = collections.defaultdict(set)
    for _, doc in docs:
        CHECKER['original_paths'](doc, declared)
    return docs, CHECKER['source_proofs']({packet[3]}, declared, seal)


def test_signed_transitive_receipt_recovers_exact_declared_original(packet):
    docs, proofs = load(packet)
    assert len(docs) == 3  # duplicate signed review reference is read once
    assert proofs[packet[3]] == [dict(path=str(packet[2]), sha256=packet[3], kind='declared_original_file')]


def seal_original_leaf(packet):
    board_path = packet[0] / 'repair-board.json'
    board = json.loads(board_path.read_text())
    board['receipts'].append(dict(path=str(packet[2]), sha256=packet[3]))
    packet[1]['repair_board_sha256'] = write(board_path, board)['sha256']


def test_explicit_sealed_original_is_verified_without_parsing_it_as_json(packet):
    seal_original_leaf(packet)
    docs, proofs = load(packet)
    assert len(docs) == 4
    assert proofs[packet[3]] == [dict(path=str(packet[2]), sha256=packet[3], kind='declared_original_file')]


def test_changed_explicit_sealed_original_is_rejected(packet):
    seal_original_leaf(packet)
    packet[2].write_bytes(b'Changed after the source was sealed')
    with pytest.raises(ValueError, match='Sealed original missing or changed'):
        load(packet)


def test_original_leaf_requires_its_explicit_absolute_path_and_digest(packet):
    board_path = packet[0] / 'repair-board.json'
    board = json.loads(board_path.read_text())
    board['receipts'].append(dict(path=packet[2].name, sha256=packet[3]))
    packet[1]['repair_board_sha256'] = write(board_path, board)['sha256']
    with pytest.raises(ValueError, match='absolute path and SHA'):
        load(packet)


def test_changed_sealed_board_is_rejected(packet):
    (packet[0] / 'repair-board.json').write_text('{}')
    with pytest.raises(ValueError, match='native input seal'):
        load(packet)


def test_changed_signed_child_cannot_reuse_old_reference(packet):
    (packet[0] / 'originals.json').write_text('[]')
    with pytest.raises(ValueError, match='missing or changed'):
        load(packet)


def test_changed_original_stays_unproved_even_with_valid_document_hashes(packet):
    packet[2].write_bytes(b'A substituted response with different bytes')
    _, proofs = load(packet)
    assert proofs[packet[3]] == []


def test_digest_shaped_neighbour_filename_is_never_guessed(packet):
    packet[2].rename(packet[0] / packet[3])
    _, proofs = load(packet)
    assert proofs[packet[3]] == []


def test_unsealed_neighbour_receipt_cannot_supply_a_source(packet):
    path = packet[0] / 'originals.json'
    ref = write(path, [])
    review = write(packet[0] / 'signed-review.json', dict(source_original_verification=dict(receipt=ref['path'], sha256=ref['sha256'])))
    plan = write(packet[0] / 'approved-plan.json', dict(operative_source_review=review))
    board = write(packet[0] / 'repair-board.json', dict(source_plan=plan, receipts=[]))
    packet[1]['repair_board_sha256'] = board['sha256']
    write(packet[0] / 'unsealed-neighbour.json', dict(sha256=packet[3], original=str(packet[2])))
    _, proofs = load(packet)
    assert proofs[packet[3]] == []

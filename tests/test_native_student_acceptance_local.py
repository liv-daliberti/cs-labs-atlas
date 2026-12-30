"""Native membership draws retain the real certified local producer identity."""
from pathlib import Path

import pytest

import native_student_acceptance as N
import school_closeout as C
from test_school_closeout_local import local as local


@pytest.fixture
def certificate(local):
    C.run_local('u', local.out)
    C.certify('u', local.out)
    binds = {name: N.file_hash(local.data / name) for name in ('students.json', 'pis.json')}
    return N.certified('u', local.out, binds), binds


def test_actual_local_certificate_survives_normal_review_lifecycle(local, certificate):
    proof, binds = certificate
    assert 'local' in proof and 'job' not in proof and 'slurm' not in proof
    N.verify_certificate('u', proof, binds)
    state = C.read(local.out / 'state.json')
    state.update(status='ready_for_promotion', draw_fingerprint={'sha256': 'fixed-draw'},
                 final_gates={'6': {'gate': 'pass'}}, metrics={'review_status': 'ready_for_promotion'})
    C.write(local.out / 'state.json', state)
    N.verify_certificate('u', proof, binds)


@pytest.mark.parametrize('change', ['producer', 'receipt', 'gate', 'native', 'certificate', 'job_fallback'])
def test_native_acceptance_rejects_changed_local_proof(local, certificate, change):
    proof, binds = certificate
    state = C.read(local.out / 'state.json')
    if change == 'producer':
        state['producer']['worker_pid'] += 1
    elif change == 'receipt':
        attempt = Path(state['local_attempt'])
        completed = C.read(attempt / 'completed.json')
        completed['returncode'] = 1
        C.write(attempt / 'completed.json', completed)
    elif change == 'gate':
        state['gates']['5']['open'] = 1
    elif change == 'native':
        state['artifacts']['students.json']['sha256'] = 'changed'
    elif change == 'certificate':
        proof['local']['completion']['completed.json']['sha256'] = 'changed'
    else:
        proof.pop('local')
        proof.update(job='123', slurm=['123', 'COMPLETED', '0:0'])
    C.write(local.out / 'state.json', state)
    with pytest.raises((ValueError, OSError)):
        N.verify_certificate('u', proof, binds)

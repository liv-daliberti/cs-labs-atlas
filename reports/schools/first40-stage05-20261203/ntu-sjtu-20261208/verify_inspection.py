"""Read back NTU's exact fresh inspection without relabeling the failed one."""
import hashlib
import json
from pathlib import Path
import subprocess

ALIAS_REVIEW = ('reports/schools/ntu-stage5-finish-20261208/independent-reviews/native06-additive-aliases.json',
                '79d92e8927d7b9ca2e63a4ac4084de9d5b63f2273b9a41f49862c5dda14ca327')
ALIAS_PROPOSAL = ('reports/schools/ntu-stage5-finish-20261208/native-receipts/native06-additive-aliases-proposal.json',
                  'ba3265639bf64273a38b3c7434ee5fe6a1a1bb97037b7ab5626b56150f242b29')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def verify(source, candidate, applied, producer, producer_job):
    reference = applied['native_validation']
    path = Path(reference['path'])
    directory = candidate / 'inspection-02'
    assert path.resolve() == (directory / 'validation.json').resolve()
    assert not path.is_symlink() and digest(path) == reference['sha256']
    validation = read(path)
    assert validation['inspection_tag'] == 'inspection-02'
    assert Path(validation['inspection_directory']).resolve() == directory.resolve()
    assert validation['native_producer_commit'] == validation['canonical_source_producer'] == producer
    assert validation['native_job']['job_id'] == producer_job
    assert all(validation[k] is True for k in ('conservation_pass', 'exact_positive_facts_preserved',
        'strict_gates_0_to_5_pass', 'gong_zero', 'new_claims_check_pass'))
    for field, name in [('conservation_sha256', 'conservation.json'), ('positive_facts_sha256', 'positive-facts.json'),
                        ('gates_sha256', 'gates.json'), ('new_claims_check_sha256', 'new-claims-check.json')]:
        assert digest(directory / name) == validation[field]
    inspection = applied['inspection_job']
    job = inspection['job_id']
    assert job != producer_job and job == validation['inspection_job_id']
    assert inspection['state'] == 'COMPLETED' and inspection['exit_code'] == '0:0'
    status = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                     '--format=JobIDRaw,State,ExitCode'], text=True)
    assert [r.split('|')[1:3] for r in status.splitlines() if r.split('|')[0] == job] == [['COMPLETED', '0:0']]
    snapshot = inspection['snapshot_commit']
    assert snapshot == validation['inspection_snapshot_commit']
    subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor', snapshot, 'HEAD'], check=True)
    assert not subprocess.check_output(['git', '-C', str(source), 'diff', '--name-only', producer, snapshot,
        '--', 'tools', 'atlas_cli', 'vendor', 'schools/ntu.toml',
        'reports/schools/seu-stage5-close-20261208/positive_facts.py',
        'reports/schools/ntu-stage5-finish-20261208/check_new_claims.py'], text=True).strip()
    helper = 'reports/schools/ntu-stage5-finish-20261208/inspect_native.py'
    original = subprocess.check_output(['git', '-C', str(source), 'show', snapshot + ':' + helper])
    assert hashlib.sha256(original).hexdigest() == digest(source / helper) == validation['inspection_helper_sha256']
    finite = validation['finite_alias_approval']
    assert finite == applied['finite_alias_approval'] and finite['exact_added_count'] == 14
    assert (finite['repository_path'], finite['sha256']) == ALIAS_REVIEW
    assert (finite['proposal_repository_path'], finite['proposal_sha256']) == ALIAS_PROPOSAL
    for relative, expected in (ALIAS_REVIEW, ALIAS_PROPOSAL):
        assert digest(source / relative) == expected
    conservation = read(directory / 'conservation.json')
    assert conservation['all_prior_facts_preserved'] and not conservation['unapproved_stable_pi_identity_changes']
    names = conservation['approved_additive_aliases']
    assert names['exact_added_count'] == 14 and names['all_prior_aliases_preserved']
    assert names['independent_review_sha256'] == ALIAS_REVIEW[1] and names['proposal_sha256'] == ALIAS_PROPOSAL[1]
    students = conservation['exact_student_row_multiset']
    assert students['equal'] and students['before_rows'] == students['after_rows'] == 1951
    assert students['missing_with_multiplicity'] == students['added_with_multiplicity'] == 0
    assert not any(row['missing'] for row in read(directory / 'positive-facts.json').values())
    claims = read(directory / 'new-claims-check.json')
    assert claims['pass'] and claims['all_new_target_claims_checked']
    assert digest(validation['mechanical_claim_check_source']['path']) == validation['mechanical_claim_check_source']['sha256'] == validation['new_claims_check_sha256']
    return dict(validation=reference, inspection_job=inspection, finite_alias_approval=finite)

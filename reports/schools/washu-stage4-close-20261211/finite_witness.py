"""Inspect one independently reviewed duplicate tuple without changing sources.

The retained complete-source checker remains authoritative for every other
claim. This exception is bound to two complete literal tuples in one original
work. It preserves the original two-group diagnostic instead of relabeling it.
"""
import copy
import hashlib
import json
from pathlib import Path


PROPOSAL_SHA = 'c27f61ca1b204843829d90ea4028a584d0f7f13ce9b00b81c72b7f57ecf14026'
GROUP_FAILURE = 'complete supported claim witnesses select 2 distinct identity groups, expected one'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def load_approval(proposal_path, review_path, review_sha):
    proposal_raw, review_raw = Path(proposal_path).read_bytes(), Path(review_path).read_bytes()
    assert hashlib.sha256(proposal_raw).hexdigest() == PROPOSAL_SHA, 'Unexpected finite source proposal'
    assert hashlib.sha256(review_raw).hexdigest() == review_sha, 'Independent finite review changed'
    proposal, review = json.loads(proposal_raw), json.loads(review_raw)
    assert review['school'] == proposal['school'] == 'washu'
    assert review['verdict'] == 'pass'
    assert review['reviewer'] and review['reviewer'] != proposal['worker']
    assert review['proposal'] == dict(path=str(Path(proposal_path).resolve()), sha256=PROPOSAL_SHA)
    assert review['approval_kind'] == 'exact_finite_duplicate_authorship_inspection_equivalence_only'
    assert review['scientific_source_changes_approved'] is False
    assert review['canonical_promotion_approved'] is False and review['native_or_final_audit_accepted'] is False
    assert review['claim'] == proposal['claim']
    assert review['exact_positions'] == proposal['positions']
    assert review['exact_native_projection_positions'] == proposal['exact_native_projection_positions']
    assert review['full_byline_sha256'] == proposal['full_byline_sha256']
    assert review['actual_source']['original_work_sha256'] == proposal['original_work_sha256']
    return proposal, dict(path=str(Path(review_path).resolve()), sha256=review_sha,
                          reviewer=review['reviewer'])


def reconcile(row, originals, evaluate, ordinary, proposal, review):
    result = ordinary(row, originals, evaluate)
    if row.get('pi') != proposal['claim']['pi'] or row.get('oa') != proposal['claim']['oa']:
        return result
    assert {k: row.get(k) for k in proposal['claim']} == proposal['claim']
    assert row['identity'] == proposal['native_identity']
    assert row['byline'] == proposal['full_byline']
    assert hashlib.sha256(encoded(row['byline']).encode()).hexdigest() == proposal['full_byline_sha256']
    assert result['failures'] == [GROUP_FAILURE], 'Finite approval cannot excuse another failure'
    assert result['supported_identity_groups'] == 2
    assert result['matched_raw_authorship_positions'] == result['supported_positions'] == proposal['positions']
    assert result['exact_native_projection_positions'] == proposal['exact_native_projection_positions']
    assert result['sweep_hit_suppresses_pi_works'] is True
    records = result['source_records']
    assert len(records) == 2
    for index, record in enumerate(records):
        assert record['raw_page'] == proposal['source_record']
        assert record['original_work_sha256'] == proposal['original_work_sha256']
        assert record['raw_authorship'] == proposal['authorships'][index]
        assert record['authorship_index_zero_based'] == proposal['positions'][index]
        assert record['raw_full_byline'] == proposal['full_byline']
        assert record['eligible_complete_witness'] and not record['nonselected_reasons']
        assert record['native_full_byline_match']
        assert record['date_check']['pass'] and record['appointment_check']['pass']
        exact_basis = [item['display_name'] for item in record['raw_authorship']['institutions']]
        exact_basis += ['text: ' + text for text in record['raw_authorship']['raw_affiliation_strings']]
        assert record['stock_individual_school_via'] == exact_basis
    assert row['authorship']['school_via'] == records[0]['stock_individual_school_via'][:3]
    assert result['date_check']['pass'] and result['appointment_check']['pass']
    original = copy.deepcopy(result)
    result['ordinary_diagnostic'] = original
    result['finite_equivalence'] = dict(
        proposal_sha256=PROPOSAL_SHA, independent_review=review,
        complete_original_tuples_retained=True, original_group_count=2,
        source_tuple_positions=proposal['positions'], exact_native_projection_positions=proposal['exact_native_projection_positions'],
        reason='Exact independently reviewed duplicate affiliation strings in the same original work; no generic normalization or source selection.')
    result['failures'] = []
    result['raw_authorship_checked'] = True
    return result

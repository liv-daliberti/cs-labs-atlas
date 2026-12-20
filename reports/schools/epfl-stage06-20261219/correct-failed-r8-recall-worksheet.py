"""Preserve source corrections to a failed worksheet without granting signoff."""
import copy
import hashlib
import json
import runpy
import sqlite3
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original = BASE / 'final-recall-r8.root-filled.json'
    review_path = REPORT / 'independent-recall-r8-diagnostic-review.json'
    assert sha(original) == 'db9587d3f9efd0926888b10926f408006e803f799f013244d36175bccd66cefa'
    assert sha(review_path) == 'e26a1f1b215ff1a794ec21d0dfedb8e30b70751b9ecba3c47edc4dc94615841e'
    review = json.loads(review_path.read_text())
    rec = json.loads(original.read_text())
    assert not (rec.get('signoff') or {}).get('reviewer')
    lengths = [len(s.get('listed', [])) for s in rec['sample']]
    assert sum(lengths) == 737
    assert sum(len(s.get('listed', [])) for s in rec['sample'] if s['verdict'] == 'readable') == 679
    helper = runpy.run_path(str(BASE / 'recall_evidence.py'))
    changes = []
    for item in review['required_worksheet_corrections']:
        sample = rec['sample'][item['sample_index']]
        assert [sample['listed'][i]['name'] for i in item['listed_indices']] == item['names']
        for index in item['listed_indices']:
            entry = sample['listed'][index]
            before = copy.deepcopy(entry)
            for key, value in item['before'].items():
                assert entry[key] == value, (item['id'], key)
            entry.update(copy.deepcopy(item['recommended_after']))
            if item['id'].startswith('R8-RECALL-CRCL'):
                version = helper['original'](item['source']['url'], item['source']['sha256'])
                assert version and R.norm_text(item['source']['quote']) in R.page_text(version['raw'])
                if entry['name'] == 'Alberto Johnsson':
                    entry.pop('exclude')
                    entry['separate_staff_roster_observation'] = before
                else:
                    entry['original_undated_alumni_observation'] = before
                entry['source_primary_event'] = copy.deepcopy(item['source'])
                entry['source_quote'] = item['source']['quote']
            changes.append(dict(correction_id=item['id'], sample_index=item['sample_index'],
                                listed_index=index, before=before, after=copy.deepcopy(entry)))
    rec['diagnostic_correction_receipt'] = dict(
        reviewer_report=review_path.name, reviewer_report_sha256=sha(review_path),
        qualification='Source corrections to the independently reviewed failed R8 worksheet only. No final signoff, scientific/native mutation or audit verdict transfer.')
    assert [len(s.get('listed', [])) for s in rec['sample']] == lengths
    out = BASE / 'final-recall-r8.root-filled.v2.json'
    assert not out.exists(), 'Preserve frozen worksheet versions'
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + '\n')
    conn = sqlite3.connect(Path(R.captures_path('epfl')).resolve().as_uri() + '?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    try:
        evaluation = R.evaluate_record('epfl', rec, conn=conn)
    finally:
        conn.close()
    assert evaluation['numbers'] == review['shadow_diagnostic_only_corrected_numbers'], evaluation
    assert evaluation['numbers']['r1_strict_recall'] < .90
    receipt = dict(school='epfl', author='codex-epfl-stage06-20261219',
                   original_worksheet_sha256=sha(original), corrected_worksheet_sha256=sha(out),
                   independent_diagnostic_sha256=sha(review_path), changes=changes,
                   all_retained_entries=737, readable_source_entries=679,
                   qualification='Metrics use the679 entries in readable source cases. All58 additional raw entries in unverifiable cases are also retained; they are not proof of absence.',
                   numbers=evaluation['numbers'], findings=evaluation['findings'],
                   final_signoff=False, scientific_inputs_changed=False, native_changed=False, original_preserved=True)
    receipt_path = REPORT / 'final-recall-r8-root-filled-v2-transition.json'
    assert not receipt_path.exists()
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(worksheet_sha256=sha(out), corrected_entries=len(changes),
                          R1=evaluation['numbers']['r1_strict_recall'],
                          eligible=evaluation['numbers']['eligible_names'],
                          recorded=evaluation['numbers']['recorded_names'])))


if __name__ == '__main__':
    main()

"""Freeze the new current-main UCSD candidate; preserve the prior unapplied plan."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

import atlas_paths as P
import overlay_root as O

report = Path(__file__).parent
bundle = P.SCRATCH / 'first40-stage05-20261203/repair-ucsd-current-main-1207/ucsd'
previous = report.parent / 'ucsd-stage5-delivery-20261206/final-frozen-promotion-plan.json'
plan = json.loads(previous.read_text())
seal = json.loads((bundle / 'repair-input-seal.json').read_text())
receipt = json.loads((bundle / 'repair-output-receipt.json').read_text())
gates = json.loads((bundle / 'repair-gates.json').read_text())
preserved = json.loads((bundle / 'preservation.json').read_text())
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert receipt['canonical_unchanged'] and not receipt['changed_inputs']
assert all(gates['gates'][str(stage)]['gate'] == 'pass' for stage in range(6))
for field in ['all_existing_pis_preserved', 'all_exact_membership_rows_preserved', 'canonical_package_unchanged',
              'all_paper_changes_source_reviewed', 'all_unresolved_relationships_preserved']:
    assert preserved[field], field
for field in ['old_anchor_losses', 'unreviewed_new_secondary_orcid_links', 'unapproved_pi_metadata_changes',
              'unapproved_missing_pi_relationships', 'unapproved_missing_student_relationships',
              'unpreserved_seven_pi_holds', 'unpreserved_two_student_holds']:
    assert not preserved[field], field
plan.update(native_bundle=str(bundle), native_job=32756840, source_and_audit_commit=seal['code_commit'],
            preservation=preserved, preceding_unapplied_plan=dict(path=str(previous.resolve()), sha256=sha(previous)))
plan['runtime_equivalence_guard'] = {
    'tools_tree': subprocess.check_output(['git', 'rev-parse', seal['code_commit'] + ':tools'], text=True).strip(),
    'charter_blob': subprocess.check_output(['git', 'rev-parse', seal['code_commit'] + ':schools/ucsd.toml'], text=True).strip()}
for name, item in seal['reviewed_patches'].items():
    assert sha(P.data(name, 'ucsd')) == item['sha256'] == plan['reviewed_sources'][name]['required_sha256']
for name in ['repair-input-seal.json', 'repair-output-receipt.json', 'repair-gates.json', 'preservation.json']:
    path = bundle / name
    plan['immutable_receipts'][name] = dict(path=str(path), sha256=sha(path))
    shutil.copy2(path, report / name)
derived = O.out_part(Path(seal['overlay']), 'ucsd', 'derived', layout='school')
for row in plan['rows']:
    assert row['target'] == str(P.data(row['name'], 'ucsd'))
    assert sha(row['target']) == row['before'], ('Canonical target changed', row['name'])
    if row['name'] != 'dblp-dump-persons-school.json.gz':
        row['source'] = str(derived / P.data(row['name'], 'ucsd').name)
        row['after'] = receipt['outputs'][row['name']]['sha256']
    assert sha(row['source']) == row['after']
homes = plan['unchanged_home_departments']
homes['private_path'] = str(derived / P.data('home-departments-school.json', 'ucsd').name)
assert sha(homes['private_path']) == sha(homes['canonical_path']) == homes['sha256']
for item in plan['immutable_receipts'].values():
    assert sha(item['path']) == item['sha256']
plan['notice'] += ' New current-main replay includes the landed explicit-person-ID appointment matching fix; prior native32756455 and its dry-run plan remain historical and unapplied.'
path = report / 'final-frozen-promotion-plan.json'
assert not path.exists()
path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n')
print(path)

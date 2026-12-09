"""Install the actual independent audit only after verified native finish, then certify all six gates."""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

if not __debug__:
    raise RuntimeError('Certification guards require Python assertions enabled.')

source = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('school_web', source / 'tools/school_web.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import atlas_paths as P


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('candidate', type=Path)
args = ap.parse_args()
candidate = args.candidate.resolve()
task = P.SCRATCH / 'sjtu-stage5-finish-20261208'
assert task.resolve() in candidate.parents and candidate.name.startswith('native-')
job = candidate.name.removeprefix('native-')
assert job.isdigit()
status = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                  '--format=JobIDRaw,State,ExitCode'], text=True)
exact = [r.split('|') for r in status.splitlines() if r.split('|')[0] == job]
assert len(exact) == 1 and exact[0][1:3] == ['COMPLETED', '0:0'], exact
seal = read(candidate / 'input-seal.json')
receipt = read(candidate / 'output-receipt.json')
preservation = read(candidate / 'preservation.json')
ready = read(candidate / 'ready-for-final-identity-review.json')
assert receipt['canonical_unchanged'] and receipt['changed_inputs'] == []
spec = importlib.util.spec_from_file_location('reconcile_native', Path(__file__).with_name('reconcile_native.py'))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
reconciled = R.reconcile(candidate)
assert reconciled == read(candidate / 'reconciliation.json')
assert receipt['reconciliation_sha256'] == ready['reconciliation_sha256'] == sha(candidate / 'reconciliation.json')
assert receipt['all_admitted_facts_preserved'] == preservation['all_admitted_facts_preserved'] is False
assert receipt['literal_native_facts_preserved'] is False and not receipt['canonical_promotion']
assert receipt['all_valid_admitted_facts_preserved'] and receipt['prior_observations_archived']
assert reconciled['all_valid_admitted_facts_preserved'] and not reconciled['unexplained_missing']
assert all(ready[k] for k in ('source_batch_complete', 'canonical_unchanged',
                             'all_valid_admitted_facts_preserved', 'prior_observations_archived',
                             'no_non_audit_gate_findings'))
producer = seal['code_commit']
assert producer == receipt['code_commit'] == ready['native_producer_commit']
delta = subprocess.check_output(['git', '-C', str(source), 'diff', '--name-only',
                                  producer, '--', 'tools', 'atlas_cli', 'vendor', 'schools'], text=True)
assert not delta.strip(), ('Actual certification runtime differs from native producer', delta)
overlay = Path(seal['overlay']).resolve()
assert candidate in overlay.parents and Path(receipt['overlay']).resolve() == overlay
audit_path = P.reviewed_path('audit-identity.json', 'sjtu', code=source)
audit = read(audit_path)
assert sha(audit_path) == '4051b6d7c81445c764435d89bab244d537e8c621469d3fe6c1c55a1c0b4df824'
assert audit['worker'] == 'codex-sjtu-stage5-finish-1208'
assert audit['reviewer'] == 'codex-sjtu-final-review-1208' and audit['worker'] != audit['reviewer']
assert audit['n'] == 50 and len(audit['sample']) == len(audit['verdicts']) == 47
assert all(v['verdict'] == 'pass' for v in audit['verdicts'])
destination = P.reviewed_path('audit-identity.json', 'sjtu', code=overlay)
assert overlay in destination.resolve().parents and not destination.is_symlink()
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
           CS_ATLAS_TOOLS=str(source / 'tools'), CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'))
prefix = 'import runpy;runpy.run_path(' + repr(str(source / 'tools/school_web.py')) + ',run_name="trusted_bootstrap");'


def child(code, *values):
    subprocess.run([sys.executable, '-I', '-u', '-c', prefix + code, *map(str, values)],
                   env=env, check=True)


# Re-evaluate the actual post-native class before writing the independently signed
# document. A changed fingerprint requires another real review, never a patched verdict.
child("import json,sys;import stage_audit as A;doc=json.load(open(sys.argv[1]));"
      "pop={k:v[0]for k,v in A.population('sjtu','identity').items()};"
      "assert pop==doc['population'];print('EXACT_POST_NATIVE_47_SOURCE_FINGERPRINTS_MATCH')", audit_path)
shutil.copy2(audit_path, destination)
child("import json,sys;from pathlib import Path;import stage_audit as A,stage_gate as G;"
      "findings,counts=A.findings('sjtu','identity');assert findings==[],findings;"
      "g={str(i):G.evaluate('sjtu',str(i))for i in range(6)};"
      "assert all(v['gate']=='pass'and v.get('open',0)==0 and not any(v.get(k)for k in "
      "('items','unwaived_items','waived_items','waiver'))for v in g.values()),g;"
      "Path(sys.argv[1]).write_text(json.dumps({'gates':g,'identity_audit':counts},ensure_ascii=False,indent=2)+'\\n')",
      candidate / 'final-gate-evaluations.json')
result = read(candidate / 'final-gate-evaluations.json')
result.update(school='sjtu', native_producer_commit=producer, candidate=str(candidate),
              all_0_to_5_pass=True, canonical_promotion=False,
              actual_completed_producer=dict(job=job, state='COMPLETED', exit_code='0:0'),
              independently_signed_audit_sha256=sha(audit_path),
              exact_post_native_47_source_fingerprints_match=True,
              all_admitted_facts_preserved=False, literal_native_facts_preserved=False,
              all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
              literal_missing=preservation['missing'], unexplained_missing={},
              reviewed_transition_receipt_hashes=reconciled['independent_review_receipt_hashes'],
              reconciliation_sha256=sha(candidate / 'reconciliation.json'),
              expected_reviewed_hashes={name: sha(P.reviewed_path(name, 'sjtu', code=source))
                                       for name in ('census-overrides-school.json',
                                                    'pi-publication-lists.json', 'audit-identity.json')},
              review_receipt_sha256=sha(source / 'reports/schools/sjtu-stage5-finish-20261208/'
                                       'independent-review/final-independent-review-receipt.json'),
              recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(candidate / 'final-gates.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(school='sjtu', gates_0_to_5='pass', audited_rows=47,
                      preserved_fact_counts=preservation['after'], canonical_promotion=False)))

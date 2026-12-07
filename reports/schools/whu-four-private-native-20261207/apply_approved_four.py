"""Apply independently approved exact four postimages to this isolated code worktree only."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
q = W.P.SCRATCH / 'stage5-whu-source-20261207'
out = W.P.SCRATCH / 'stage5-whu-native-20261207'
out.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
semantic = lambda obj: hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
proposal = q / 'four-finite-primary-amendment-proposals.json'
assert sha(proposal) == '08843933de55a2320f6ba885c5f810d273e70b814708bdea0b208f0b94330bb6'
approval = Path('reports/schools/first40-stage05-20261203/whu-four-independent-finite-amendment-review.json')
assert sha(approval) == '60772d9197ab16a495a6c3b93b4f4017efa185cff7b4031c3af65861adeac222'
a, review = json.loads(proposal.read_text()), json.loads(approval.read_text())
assert review['verdict'] == 'PASS_ALL4_FINITE_PRIMARY_AMENDMENTS_ONLY'
approved = {x['person']: x['approved_proposed_postimage_sha256'] for x in review['cases']}
for case in a['cases']:
    assert semantic(case['proposed_postimages']) == approved[case['person']]
for e in review['actual_originals']:
    assert sha(Path(e['artifact'])) == e['sha256']
layers = {'census_override': 'census-overrides-school.json', 'identity_binding': 'identity-bindings-school.json',
          'credited_works': 'pi-publication-lists.json'}
patches = {}
for layer, file in layers.items():
    canonical = W.P.data(file, 'whu')
    branch = W.P.data(file, 'whu', root=Path.cwd(), layout='split')
    assert branch.resolve().is_relative_to(Path.cwd().resolve()) and not branch.is_symlink()
    assert branch.read_bytes() == canonical.read_bytes()
    old = json.loads(branch.read_text())
    new = copy.deepcopy(old)
    for case in a['cases']:
        name = case['person']
        assert old.get(name) == case['exact_preimages'][layer]
        if case['proposed_postimages'][layer] != case['exact_preimages'][layer]:
            new[name] = copy.deepcopy(case['proposed_postimages'][layer])
    changed = [name for name in set(old) | set(new) if old.get(name) != new.get(name)]
    assert all(n in approved for n in changed)
    for name in set(old) - set(approved):
        assert old[name] == new[name]
    before_hash = sha(branch)
    branch.write_text(json.dumps(new, ensure_ascii=False, indent=2) + '\n')
    patches[file] = dict(branch_path=str(branch), canonical_path=str(canonical), before_sha256=before_hash,
                         after_sha256=sha(branch), changed_people=changed, all_other_people_exact=True)
guards = json.loads((q / 'canonical-input-guards-before.json').read_text())
for path, before in guards.items():
    p = Path(path)
    current = dict(sha256=sha(p), bytes=p.stat().st_size) if p.exists() else None
    assert current == before
receipt = dict(status='EXACT_INDEPENDENTLY_APPROVED_FOUR_APPLIED_TO_ISOLATED_WORKTREE_ONLY',
               proposal_sha256=sha(proposal), independent_approval_sha256=sha(approval),
               independent_approval_commit='94b24a1e1', local_report_import_commit='41e0dc943',
               approved_postimage_semantic_sha256=approved, patches=patches,
               all7canonical_source_guards_unchanged=True, all8primary_originals_unchanged=True,
               aliases_identifiers_periods_or_student_facts_added=False, native_or_gate_run=False,
               canonical_source_writes=[])
(out / 'exact-four-application-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('Applied exact approved four person postimages to3isolated-worktree source files; canonical sources unchanged.')

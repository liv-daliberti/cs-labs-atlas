"""Apply the reviewed native promotion with preimage guards and rollback."""
import collections
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P
import schema_check

B = P.SCRATCH / 'sjtu-finish-20261207'
R = P.ROOT / 'reports/papers/sjtu-finish-20261207'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


review_path = B / 'sources-b/native-promotion-review.json'
assert sha(review_path) == '56d51e5ba0bce0983577757d2357dc911528d92b8bc4858dc4d359b95e7de0eb'
review = load(review_path)
assert review['status'] == 'independent_native_promotion_integration_review_passed' and not review['findings']
plan = load(B / 'prepared-apply.json')
validation = load(B / 'promotion-validation.json')
assert validation['schemas_passed'] == 6 and validation['labs_recovered'] == 17
assert not (B / 'canonical-apply-receipt.json').exists(), 'Already applied'
assert len(plan['targets']) == 7
landed_commit = subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip()
source_equivalence = {}
collector_only = {'tools/cv50_affiliation_audit.py', 'tools/cv50_integrate.py', 'tools/unit_history_school.py'}
for label, commit in [('native', plan['native_code_commit']), ('landed', landed_commit)]:
    listing = subprocess.check_output(['git', '-C', str(P.CODE), 'ls-tree', '-r', commit, '--', 'tools'], text=True)
    core = '\n'.join(line for line in listing.splitlines() if line.split('\t')[-1] not in collector_only)
    source_equivalence[label + '_tools_core_sha256'] = hashlib.sha256(core.encode()).hexdigest()
assert source_equivalence['native_tools_core_sha256'] == source_equivalence['landed_tools_core_sha256'], 'Native tools changed since trial; review before applying'
source_equivalence['excluded_unrelated_collectors'] = sorted(collector_only)
source_equivalence['unit_history_exclusion_reason'] = 'Standalone upstream capture/census-source generator; no tool imports it and direct pihier build does not invoke it. SJTU census and reviewed sources are already frozen. Its later NTU card-extraction edits do not affect this native replay.'
native_charter = subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', plan['native_code_commit'] + ':schools/sjtu.toml'], text=True).strip()
landed_charter = subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', landed_commit + ':schools/sjtu.toml'], text=True).strip()
assert native_charter == landed_charter
source_equivalence['sjtu_charter'] = native_charter
for path, digest in plan['source_artifacts'].items():
    assert sha(path) == digest, ('source_changed', path)
for rel, digest in plan['reviewed_inputs_current'].items():
    assert sha(P.CODE / rel) == digest, ('reviewed_input_changed', rel)
for name, digest in validation['native_source_hashes'].items():
    source = B / 'overlay-v2'
    import overlay_root as O
    assert sha(O.out_part(source, 'sjtu', 'derived', layout='school') / name) == digest
for stem in ['pis', 'students', 'lab_papers', 'student_papers', 'report', 'copies']:
    suffix = '.jsonl.gz' if stem.endswith('papers') else '.json'
    errors = schema_check.validate_file(B / 'promotion' / (stem + suffix), load(P.CODE / 'schemas' / (stem + '.schema.json')))
    assert not errors, (stem, errors[:3])
for target, record in plan['targets'].items():
    assert sha(target) == record['preimage_sha256'], ('canonical_changed', target)
    assert sha(record['source']) == record['prepared_sha256'], ('prepared_changed', target)
backup = B / 'canonical-backups'
backup.mkdir(exist_ok=False)
for target, record in plan['targets'].items():
    slot = backup / hashlib.sha256(target.encode()).hexdigest()[:16]
    slot.mkdir()
    record['backup'] = str(slot / Path(target).name)
    shutil.copy2(target, record['backup'])
    assert sha(record['backup']) == record['preimage_sha256']
applied = []
try:
    # Raw source restoration precedes the package that was built from it.
    for target, record in sorted(plan['targets'].items(), key=lambda item: ('/derived/' in item[0], item[0])):
        path = Path(target)
        temporary = path.with_name('.' + path.name + '.sjtu-finish23.tmp')
        assert not temporary.exists()
        shutil.copyfile(record['source'], temporary)
        assert sha(target) == record['preimage_sha256'], ('concurrent_canonical_change', target)
        os.replace(temporary, path)
        applied.append(target)
        assert sha(target) == record['prepared_sha256']
    pis = load(P.data('pis.json', 'sjtu'))
    rows = [json.loads(line) for line in gzip.open(P.data('lab_papers.jsonl.gz', 'sjtu'), 'rt')]
    counts = collections.Counter(row['pi'] for row in rows)
    assert len(rows) == validation['papers_after']
    assert sum(not counts[pi['pi']] for pi in pis) == validation['after_zero']
    assert len(pis) == validation['total_pi_labs']
    assert all(pi['counts']['labPapers'] == counts[pi['pi']] for pi in pis)
    assert all(counts[pi['pi']] == pi['after'] for pi in load(R / 'final-selection.json'))
except BaseException:
    for target in reversed(applied):
        path = Path(target)
        temporary = path.with_name('.' + path.name + '.sjtu-finish23-rollback.tmp')
        shutil.copyfile(plan['targets'][target]['backup'], temporary)
        os.replace(temporary, path)
    raise
plan.update(independent_integration_review=dict(path=str(review_path),sha256=sha(review_path)),source_equivalent_landed_commit=landed_commit, source_tree_equivalence=source_equivalence, canonical_applied=True, applied_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), schemas_checked=6, exact_per_lab_counts_verified=True, labs_recovered=validation['labs_recovered'], paper_links_added=validation['added_paper_links'], student_paper_links_added=validation['added_student_paper_links'])
save(B / 'canonical-apply-receipt.json', plan)
save(R / 'canonical-apply-receipt.json', plan)
validation['status'] = 'canonical_applied'
save(R / 'promotion-validation.json', validation)
print(json.dumps({k: validation[k] for k in ['labs_recovered','added_paper_links','added_student_paper_links','before_zero','after_zero','schemas_passed']}), flush=True)

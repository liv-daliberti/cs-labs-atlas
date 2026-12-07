"""Apply the reviewed144-lab promotion with preimage guards and rollback."""
import collections
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil

import atlas_paths as P
import schema_check

B = P.SCRATCH / 'sjtu144-20261207'
R = P.ROOT / 'reports/papers/sjtu144-20261207'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


plan = load(B / 'prepared-apply.json')
validation = load(B / 'promotion-validation.json')
assert validation['schemas_passed'] == 6 and validation['labs_recovered'] == 144
assert not (B / 'canonical-apply-receipt.json').exists(), 'Already applied'
assert len(plan['targets']) == 8
for path, digest in plan['source_artifacts'].items():
    assert sha(path) == digest, ('source_changed', path)
for rel, digest in plan['reviewed_inputs_current'].items():
    assert sha(P.CODE / rel) == digest, ('reviewed_input_changed', rel)
for name, digest in validation['native_source_hashes'].items():
    source = P.SCRATCH / 'papers50-easy-20261207/overlay-sjtu-cache-refresh'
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
        temporary = path.with_name('.' + path.name + '.sjtu144.tmp')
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
    assert sum(not counts[pi['pi']] for pi in pis) == 73
    assert len(pis) == validation['total_pi_labs']
    assert all(pi['counts']['labPapers'] == counts[pi['pi']] for pi in pis)
    assert all(counts[pi['pi']] == pi['after'] for pi in load(R / 'final-selection.json'))
except BaseException:
    for target in reversed(applied):
        path = Path(target)
        temporary = path.with_name('.' + path.name + '.sjtu144-rollback.tmp')
        shutil.copyfile(plan['targets'][target]['backup'], temporary)
        os.replace(temporary, path)
    raise
plan.update(canonical_applied=True, applied_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), schemas_checked=6, exact_per_lab_counts_verified=True, labs_recovered=144, paper_links_added=5380, student_paper_links_added=validation['added_student_paper_links'])
save(B / 'canonical-apply-receipt.json', plan)
save(R / 'canonical-apply-receipt.json', plan)
validation['status'] = 'canonical_applied'
save(R / 'promotion-validation.json', validation)
print('Applied all144 SJTU lab recoveries:5380 qualifying paper links;217 ->73 empty labs; six schemas and exact per-lab recount passed.', flush=True)

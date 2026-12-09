"""Exercise exact approval, additional-loss and source-date guards on isolated copies."""
import argparse
import gzip
import importlib.util
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('reconcile_native', HERE / 'reconcile_native.py')
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('candidate', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    candidate, output = args.candidate.resolve(), args.output.resolve()
    assert not output.exists()
    output.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location('positive_facts', HERE.parent / 'seu-stage5-close-20261208/positive_facts.py')
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    original = R.reconcile(candidate)
    assert original['literal_native_facts_preserved'] is False
    assert original['all_admitted_facts_preserved'] is False
    assert original['all_valid_admitted_facts_preserved'] and original['unexplained_missing'] == {}
    manifest = R.read(candidate / 'native-output-manifest.json')
    original_after = Path(manifest['pis.json']['path']).parent
    rows = F.read(original_after / 'lab_papers.jsonl.gz')

    def fixture(name, modified):
        root = output / name
        root.mkdir()
        (root / 'admitted').symlink_to(candidate / 'admitted', target_is_directory=True)
        for file in ('input-seal.json', 'identity-source-frame.json'):
            shutil.copy2(candidate / file, root / file)
        derived = root / 'outputs'
        derived.mkdir()
        for file in R.NAMES:
            if file != 'lab_papers.jsonl.gz':
                (derived / file).symlink_to(original_after / file)
        with gzip.open(derived / 'lab_papers.jsonl.gz', 'wt') as stream:
            for row in modified:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        altered_manifest = dict(manifest, **{'pis.json': dict(path=str(derived / 'pis.json'))})
        (root / 'native-output-manifest.json').write_text(json.dumps(altered_manifest))
        before, after = F.facts(root / 'admitted'), F.facts(derived)
        missing = {k: sorted(v - after[k]) for k, v in before.items() if v - after[k]}
        (root / 'preservation.json').write_text(json.dumps(dict(missing=missing, all_admitted_facts_preserved=not missing)))
        return root

    retained = {R.claim(r) for r in rows}
    victim = next(r for r in F.read(candidate / 'admitted/lab_papers.jsonl.gz') if R.claim(r) in retained)
    extra = fixture('additional_unreviewed_loss', [r for r in rows if R.claim(r) != R.claim(victim)])
    rejected = R.reconcile(extra)
    assert rejected['all_valid_admitted_facts_preserved'] is False
    assert R.claim(victim) in rejected['unexplained_missing']['lab_paper_claims']
    transition = R.read(HERE / next(iter(R.APPROVALS)))['reviewed_transitions'][0]
    changed = []
    for row in rows:
        row = dict(row)
        if R.claim(row) == transition['exact_after_atom']:
            row['dated_by'] = dict(row['dated_by'], oa_date='2099-01-01')
        changed.append(row)
    stale = fixture('corrupted_original_date', changed)
    try:
        R.reconcile(stale)
    except AssertionError:
        stale_rejected = True
    else:
        stale_rejected = False
    assert stale_rejected
    key = next(iter(R.APPROVALS))
    original_hash = R.APPROVALS[key]
    try:
        R.APPROVALS[key] = '0' * 64
        try:
            R.reconcile(candidate)
        except AssertionError:
            wrong_receipt_rejected = True
        else:
            wrong_receipt_rejected = False
    finally:
        R.APPROVALS[key] = original_hash
    assert wrong_receipt_rejected
    result = dict(exact_approved_transitions_accounted=True, literal_false_flag_retained=True,
                  additional_unreviewed_loss_rejected=True, corrupted_original_date_rejected=True,
                  wrong_signed_receipt_hash_rejected=True, scientific_or_canonical_writes=False,
                  actual_failed_preservation_sha256=R.sha(candidate / 'preservation.json'))
    (output / 'guard-checks.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()

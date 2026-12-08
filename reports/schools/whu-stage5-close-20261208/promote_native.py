"""Plan/apply the exact independently reviewed WHU package after its source decisions land."""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import school_closeout as C


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def target(name):
    return P.school_part('whu', 'derived') / name if name == 'report.md' else P.data(name, 'whu')


def promote(candidate, supplemental, apply):
    assert P.overlay_main() is None, 'Canonical data routes are required.'
    candidate, supplemental = candidate.resolve(), supplemental.resolve()
    task = (P.SCRATCH / 'whu-stage5-close-20261208').resolve()
    assert task in candidate.parents and candidate.name.startswith('full-batch-native-')
    assert task in supplemental.parents
    output = task / 'promotion'
    output.mkdir(exist_ok=True)
    seal = read(candidate / 'input-seal.json')
    native = read(candidate / 'output-receipt.json')
    preservation = read(candidate / 'preservation.json')
    final = read(candidate / 'final-gates.json')
    supplement = read(supplemental)
    assert native['canonical_unchanged'] and not native['changed_inputs']
    assert preservation['all_admitted_facts_preserved'] and not preservation['missing']
    assert final['all_0_to_5_pass'] and all(final['gates'][str(i)]['gate'] == 'pass' for i in range(6))
    assert supplement['person'] == '怀念' and supplement['verdict'] == 'pass'
    assert supplement['reviewer'] != supplement['worker'] and supplement['reviewer']
    assert supplement['native_work_verdicts'] and all(v['verdict'] == 'pass' for v in supplement['native_work_verdicts'])
    overlay = Path(seal['overlay']).resolve()
    assert candidate in overlay.parents
    changed_code = subprocess.check_output(
        ['git', '-C', str(P.CODE), 'diff', '--name-only', seal['code_commit'], 'HEAD', '--', 'tools', 'atlas_cli', 'vendor', 'schools'],
        text=True).splitlines()
    assert not changed_code, ('Builder/gate code changed; reconcile before promotion', changed_code)
    source = Path(__file__).resolve().parents[3]
    patched = seal['private_patches_pending_current_independent_audit']
    expected = {str(P.data(n, 'whu')): item['sha256'] for n, item in patched.items()}
    audit_source = P.data('audit-identity.json', 'whu', root=source, layout='split')
    audit = read(audit_source)
    assert audit['reviewer'] and audit['reviewer'] != audit['worker']
    assert audit['verdicts'] and all(v['verdict'] == 'pass' for v in audit['verdicts'])
    expected[str(P.data('audit-identity.json', 'whu'))] = sha(audit_source)
    specs = C.input_specs('whu')
    for filename, original in seal['canonical_inputs'].items():
        path = Path(filename)
        if path.name == 'whu.toml' and ('job-code-' in filename or 'atlas-code-' in filename):
            path = P.SCHOOL_CONFIGS / 'whu.toml'
        content = specs.get(str(path), {}).get('content', 'sha256' in (original or {}))
        current = C.fingerprint(path, content)
        desired = expected.get(str(path))
        if desired:
            landed = current is not None and current.get('sha256') == desired
            assert landed if apply else (landed or current == original), ('Reviewed decision differs', path)
        else:
            assert current == original, ('Canonical input changed since the producer', path)
    # The stock audit is signed after native completion. Its exact file and the
    # supplemental positive binding review are separately bound to delivery.
    overlay_audit = P.data('audit-identity.json', 'whu', root=overlay, layout='split')
    assert sha(overlay_audit) == sha(audit_source)
    rows = []
    for name, item in native['complete_native_outputs'].items():
        if item['fingerprint'] is None:
            continue
        src, dst = Path(item['path']).resolve(), target(name)
        before = seal['canonical_output_preimages'][name]
        assert str(dst) == before['path']
        assert overlay in src.parents and not src.is_symlink()
        assert C.fingerprint(src) == item['fingerprint'], src
        assert C.fingerprint(dst) == before['fingerprint'], ('Canonical output changed', dst)
        rows.append(dict(name=name, source=str(src), destination=str(dst), before=before['fingerprint'], after=item['fingerprint']))
    checks = dict(school='whu', producer_commit=seal['code_commit'], code_differences=changed_code,
                  landed_reviewed_sha256=expected,
                  seal_sha256=sha(candidate / 'input-seal.json'), native_receipt_sha256=sha(candidate / 'output-receipt.json'),
                  preservation_sha256=sha(candidate / 'preservation.json'), final_gates_sha256=sha(candidate / 'final-gates.json'),
                  signed_identity_audit_sha256=sha(audit_source), supplemental_Huai_review_sha256=sha(supplemental))
    destination = output / ('applied.json' if apply else 'plan.json')
    assert not destination.exists(), destination
    if apply:
        frozen = read(output / 'plan.json')
        assert rows == frozen['rows'] and checks == frozen['checks'], 'Frozen delivery plan changed.'
        # Registered logical names can alias one physical output (report.md and
        # census-report.md). Validate their equivalence before writing each path once.
        unique = {}
        for row in rows:
            prior = unique.get(row['destination'])
            if prior is not None:
                assert all(row[k] == prior[k] for k in ('source', 'before', 'after')), ('Conflicting output aliases', row)
            else:
                unique[row['destination']] = row
        # Validate every row before the first canonical write.
        for row in unique.values():
            assert C.fingerprint(row['source']) == row['after']
            assert C.fingerprint(row['destination']) == row['before']
            assert not (output / 'before' / row['name']).exists()
            assert not Path(row['destination']).with_name(Path(row['destination']).name + '.whu-stage5-delivery-1208').exists()
        for row in unique.values():
            src, dst = Path(row['source']), Path(row['destination'])
            backup = output / 'before' / row['name']
            backup.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                shutil.copy2(dst, backup)
                assert C.fingerprint(backup) == row['before']
            temporary = dst.with_name(dst.name + '.whu-stage5-delivery-1208')
            shutil.copyfile(src, temporary)
            temporary.replace(dst)
            assert C.fingerprint(dst) == row['after']
    destination.write_text(json.dumps(dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                          applied=apply, rows=rows, checks=checks), ensure_ascii=False, indent=2) + '\n')
    print(destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--supplemental', required=True, type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--plan', action='store_true')
    action.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    promote(args.candidate, args.supplemental, args.apply)

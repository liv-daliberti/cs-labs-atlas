"""Promote verified census outputs only when all frozen inputs still match.

Run after landing the source repairs. Existing collection records remain byte-for-byte
JSON-equivalent; changed concurrent inputs cause a refusal before any output is written.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P
import stage_gate as SG

SCHOOLS = ('pku', 'usc', 'stonybrook', 'northwestern', 'mbzuai')
RUN = P.SCRATCH / 'stage2-five-1213'
REPO = Path(__file__).resolve().parents[3]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    manifest_path = RUN / 'input-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    signoff = json.loads((RUN / 'independent/independent.json').read_text())
    assert signoff['status'] == 'approve_five_private_stage2_reconciliations'
    assert signoff['input_manifest_sha256'] == sha(manifest_path)
    assert set(signoff['schools']) == set(SCHOOLS)
    assert all(signoff['checks'].values())
    checks, writes, snapshots = [], [], {}
    preserved_website_updates = []
    for key in SCHOOLS:
        item = manifest['schools'][key]
        private = RUN / key / 'overlay'
        result = json.loads((RUN / key / 'replay-result.json').read_text())
        assert not result['removed_faculty'], (key, 'faculty loss')
        assert all(v['gate'] == 'pass' for v in result['gates'].values()), key
        verification_path = RUN / 'independent' / ('verification-' + key + '.json')
        verification = json.loads(verification_path.read_text())
        assert verification['independent_reviewer'] != 'codex-stage2-five-1213'
        assert not verification['audit_findings'], key
        assert verification['old_collection_people_preserved'] and verification['old_collection_nonpeople_preserved'], key
        assert verification['audit_unchanged_sha256'] == result['audit_sha256'], key
        # All reviewed files were frozen; exact changes are restricted to the two
        # explicitly authored, independently checked source fixes landed with this report.
        for review in item['reviewed']:
            src = Path(review['source'])
            expected = review.get('proposed_sha256', review['sha256'])
            current = sha(src)
            if src.name in {'lab-websites.json', 'person-website-review.json'}:
                # Stage 3 website reviews are never census inputs or batch outputs.
                # Preserve the current files; record any independent concurrent work.
                if current != expected:
                    preserved_website_updates.append(dict(source=str(src), before_sha256=expected, current_sha256=current))
                continue
            assert current == expected or (not args.apply and current == review['sha256']), (key, 'concurrent reviewed input changed', str(src))
        for source in item['inputs']:
            src = Path(source['source'])
            assert sha(src) == source['sha256'], (key, 'concurrent source input changed', str(src))
        for name in ('census-faculty.json', 'listings.json', 'census-report.md'):
            record = item['outputs'][name]
            target = P.data(name, key)
            assert str(target) == record['source'] and sha(target) == record['sha256'], (key, name, 'concurrent output changed')
            # Route using the existing overlay placement helper rather than inventing a per-school layout.
            import overlay_root as O
            part = 'listings' if name == 'listings.json' else 'derived'
            directory = O.out_part(private, key, part, P.data_layout())
            source = directory / ('derived/listings.json' if name == 'listings.json' else target.name)
            assert source.is_file() and source.resolve().is_relative_to(private.resolve()), source
            writes.append((key, name, target, source.read_bytes()))
        if key == 'stonybrook':
            source = P.data('rows.json', key)
            assert sha(source) == next(r['sha256'] for r in item['inputs'] if r['name'] == 'rows.json')
            import overlay_root as O
            corrected = O.out_part(private, key, 'listings', P.data_layout()) / 'derived/rows.json'
            old = json.loads(source.read_text())
            new = json.loads(corrected.read_text())
            rejected = result['rejected_non_person_observations']
            assert len(rejected) == 13 and new == [r for r in old if r not in rejected]
            writes.append((key, 'rows.json', source, corrected.read_bytes()))
        target = P.data('collection.json.gz', key)
        assert sha(target) == item['outputs']['collection.json.gz']['sha256'], (key, 'concurrent collection changed')
        import overlay_root as O
        source = O.out_part(private, key, 'derived', P.data_layout()) / 'collection.json.gz'
        with gzip.open(target, 'rt') as stream:
            old = json.load(stream)
        with gzip.open(source, 'rt') as stream:
            new = json.load(stream)
        assert new['people'][:len(old['people'])] == old['people']
        assert {k: v for k, v in new.items() if k != 'people'} == {k: v for k, v in old.items() if k != 'people'}
        if new != old:
            writes.append((key, 'collection.json.gz', target, source.read_bytes()))
        checks.append(dict(school=key, audit_sha256=result['audit_sha256'], review_sha256=result['review_sha256'],
                           independent_receipt=str(verification_path), independent_receipt_sha256=sha(verification_path),
                           old_faculty=result['old_faculty'], new_faculty=result['new_faculty'],
                           source_partition=result['source_partition']))
    plan = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), school_checks=checks,
                preserved_concurrent_website_reviews=preserved_website_updates,
                outputs=[dict(school=k, name=n, target=str(p), before_sha256=sha(p), after_sha256=hashlib.sha256(data).hexdigest())
                         for k, n, p, data in writes], apply=args.apply)
    (RUN / 'promotion-plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1) + '\n')
    if not args.apply:
        print('Promotion checks pass for five schools; prepared', len(writes), 'exact outputs. No writes applied.')
        return
    # Review repairs must already be integrated. No output promotion can precede its reviewed evidence.
    subprocess.run(['git', '-C', str(P.CODE), 'merge-base', '--is-ancestor',
                    subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(), 'HEAD'], check=True)
    for key, name, target, _ in writes:
        backup = RUN / key / 'promotion-before' / name
        assert not backup.exists(), ('promotion already started; inspect receipt before retry', backup)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup)
        snapshots[target] = backup
    applied = []
    try:
        for key, name, target, data in writes:
            temp = target.with_name(target.name + '.stage2-five-1213.tmp')
            assert not temp.exists(), temp
            temp.write_bytes(data)
            os.replace(temp, target)
            applied.append(target)
        live = {key: {stage: SG.evaluate(key, stage) for stage in ('0', '1', '2')} for key in SCHOOLS}
        assert all(r['gate'] == 'pass' for stages in live.values() for r in stages.values()), live
    except BaseException:
        for target in reversed(applied):
            shutil.copy2(snapshots[target], target)
        raise
    # Only Stage 2 records are within this task's output scope; earlier stages are read-only checks.
    at = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for key in SCHOOLS:
        path = P.school_part(key, 'reports') / 'stage-2-gate.json'
        path.write_text(json.dumps(dict(school=key, at=at, run=None, result=live[key]['2']), indent=1) + '\n')
    receipt = dict(plan, live=live, applied=True, completed_at=at)
    (RUN / 'promotion-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + '\n')
    print('Five schools now pass live Stage 0–2; all existing collection people, works and links conserved.')


if __name__ == '__main__':
    main()

"""Recover exact prior reviewed appointment records without replacing newer facts."""
import argparse
import base64
import collections
import copy
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path

module_path = Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_fulltext_affiliation.py'
spec = importlib.util.spec_from_file_location('_appointment_source_bootstrap', module_path)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
import atlas_paths as P  # noqa: E402


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def original_proof(item, originals):
    source = originals / item['original_file']
    record = json.load(gzip.open(source, 'rt'))
    digest = hashlib.sha256(base64.b64decode(record['raw_base64'], validate=True)).hexdigest()
    assert digest == record['sha256'] == item['sha256'], source
    quote = ' '.join(item['quote'].split())
    texts = [' '.join(record.get(field, '').split()) for field in ('text', 'layout_text')]
    return dict(url=item['url'], sha256=digest, original_file=str(source), quote=item['quote'],
                literal_quote_matches=any(quote in text for text in texts))


def recover(old_path, originals, worktree, apply=False):
    root = P.SCRATCH / 'madison-usc-nanjing-20261209'
    private = root / 'private-usc'
    assert P.CODE.resolve() == private.resolve()
    target = P.data('census-overrides-school.json', 'usc')
    current = json.loads(target.read_text())
    old = json.loads(old_path.read_text())
    updated = copy.deepcopy(current)
    native = json.loads((root / 'baseline' / 'usc' / 'pis.json').read_text())
    aliases = collections.defaultdict(set)
    for pi in native:
        for name in pi['names'] + [pi['pi']]:
            aliases[name].add(pi['pi'])
    restored, conflicts, proof_failures = [], [], []
    for name, previous in old.items():
        periods = previous.get('periods')
        if not periods:
            continue
        key = name if name in current else next(iter(aliases[name])) if len(aliases[name]) == 1 else name
        present = current.get(key) or {}
        if 'periods' in present:
            if present['periods'] != periods:
                conflicts.append(dict(name=name, current_key=key, why='Existing period decision differs; no automatic replacement'))
            continue
        evidence = []
        for period in periods:
            assert period.get('reviewed') and period.get('evidence'), (name, period)
            for item in period['evidence']:
                proof = original_proof(item, originals)
                evidence.append(proof)
                if not proof['literal_quote_matches']:
                    proof_failures.append(dict(name=name, source=proof['original_file'], quote=item['quote'], why='Prior quote needs exact source replay inspection'))
        updated.setdefault(key, {})['periods'] = periods
        restored.append(dict(name=name, current_key=key, periods=periods, original_evidence=evidence))
    packet = dict(status='Prior reviewed fact recovery; no new dates, roles or person identity decisions',
                  source=dict(path=str(old_path), sha256=sha(old_path)), target=str(target), before_sha256=sha(target),
                  restored=restored, conflicts=conflicts, proof_failures=proof_failures,
                  applied=False)
    destination = root / 'usc-appointment-restoration.json'
    destination.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
    if apply:
        assert not conflicts and not proof_failures, 'Retain the source packet and inspect the conflicts before application'
        branch_file = P.reviewed_path('census-overrides-school.json', 'usc', code=worktree)
        assert sha(branch_file) == sha(target), 'Branch/candidate preimages differ; do not overwrite another change'
        for name, row in current.items():
            assert all(updated[name][field] == value for field, value in row.items()), name
        original = root / 'usc-overrides-before-period-restoration.json'
        assert not original.exists(), original
        original.write_bytes(target.read_bytes())
        encoded = json.dumps(updated, ensure_ascii=False, indent=1) + '\n'
        target.write_text(encoded)
        branch_file.write_text(encoded)
        packet.update(applied=True, after_sha256=sha(target))
        destination.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(restored=len(restored), conflicts=len(conflicts), source_quote_failures=len(proof_failures), applied=packet['applied'])))
    for row in restored:
        print(json.dumps(dict(name=row['name'], current_key=row['current_key'], dates=[{k:p.get(k) for k in ('start','end','asof')} for p in row['periods']]), ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-file', type=Path, required=True)
    parser.add_argument('--originals', type=Path, required=True)
    parser.add_argument('--worktree', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    recover(args.source_file, args.originals, args.worktree, args.apply)

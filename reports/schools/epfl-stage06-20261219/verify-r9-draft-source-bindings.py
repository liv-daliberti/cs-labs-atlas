"""Check only new literal source bindings; confer no scientific source verdict."""
import hashlib
import json
import os
import runpy
import sqlite3
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
PARTS = [
    'proposed-r9-precision-source-repairs.v2.json',
    'proposed-r9-pi-basis-date-repairs.v1.json',
    'proposed-r9-owned-profile-memberships.v2.json',
    'proposed-r9-complete-disal-memberships.v2.json',
    'proposed-r9-complete-plain-roster-memberships.v1.json',
    'proposed-r9-plain-roster-corrections.v2.json',
    'proposed-r9-qualified-student-memberships.v1.json',
    'proposed-r9-complete-sacs-alumni-memberships.v1.json',
    'proposed-r9-complete-biorob-project-memberships.v2.json',
    'proposed-r9-mario-formal-thesis-identity.v1.json',
    'proposed-r9-complete-direct-unit-repairs.v1.json',
    'proposed-r9-protected-existing-roster-episodes.v1.json',
    'proposed-r10-disal-dlab-existing-episodes.v1.json',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = Path(os.environ['EPFL_SOURCE_CHECK_OUT'])
    assert output.resolve().is_relative_to(BASE.resolve()) and not output.exists()
    helpers = runpy.run_path(str(BASE / 'recall_evidence.py'))
    seen = {p.resolve() for p, _, _ in helpers['connections']}
    for name, *_ in P.DATA_FILES:
        if not name.endswith('captures.sqlite'):
            continue
        path = P.data(name, 'epfl')
        if not path.exists() or path.resolve() in seen:
            continue
        seen.add(path.resolve())
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        helpers['connections'].append((path, conn, {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}))
    native_sources = set()
    for group in R._students('epfl').values():
        for member in group:
            for rel in member['relations']:
                native_sources.update((s['url'], s['sha256'], s.get('quote') or '') for s in rel.get('sources', []))
    proofs = {}

    def add(source, case_id, filename):
        key = source['url'], source['sha256'], source.get('quote') or ''
        proofs.setdefault(key, []).append(dict(case_id=case_id, part=filename))

    bindings = []
    for filename in PARTS:
        path = REPORT / filename
        part = json.loads(path.read_text())
        bindings.append(dict(file=filename, sha256=sha(path)))
        for case in part.get('new_membership_cases', []):
            for m in case['memberships']:
                student = m['student']
                for source in [student] + student.get('additional_sources', []) + student.get('alias_evidence', []):
                    add(source, case['case_id'], filename)
        for case in part.get('correction_cases', []):
            d = case['correction']
            sources = d.get('evidence', []) + [s for rel in d.get('relations', []) for s in rel.get('sources', [])]
            for source in sources:
                if (source['url'], source['sha256'], source.get('quote') or '') not in native_sources:
                    add(source, case['case_id'], filename)
        for case in part.get('identity_cases', []):
            for source in case['identity_decision']['evidence']:
                add(source, case['case_id'], filename)
    originals, checks, issues = {}, [], []
    for (url, digest, quote), contexts in proofs.items():
        key = url, digest
        if key not in originals:
            v = helpers['original'](url, digest)
            if v:
                assert hashlib.sha256(v['raw']).hexdigest() == digest
                originals[key] = dict(found=True, raw_normalized=R.norm_text(v['raw'].decode('utf-8', errors='replace')), visible_normalized=R.page_text(v['raw']), receipt={k: v[k] for k in ('source_url', 'url', 'sha256', 'status', 'year', 'fetched_at', 'store', 'table')})
            else:
                originals[key] = dict(found=False)
        original = originals[key]
        matched = bool(quote) and original['found'] and any(R.norm_text(quote) in original[k] for k in ('raw_normalized', 'visible_normalized'))
        checks.append(dict(url=url, sha256=digest, quote=quote, original_found=original['found'], literal_quote_matched=bool(matched), contexts=contexts))
        if not matched:
            issues.append(checks[-1])
    result = dict(school='epfl', checked_by='codex-epfl-stage06-20261219', proposal_part_bindings=bindings, source_receipts=[v['receipt'] for v in originals.values() if v['found']], literal_source_checks=checks, issues=issues, counts=dict(parts=len(bindings), source_keys=len(originals), recovered_source_keys=sum(v['found'] for v in originals.values()), distinct_new_source_triples=len(proofs), issues=len(issues)), qualification='Mechanical original-byte and literal-quote checks only. No role, school, identity, chronology, roster completeness, scientific mutation or final precision/recall approval. The revised45profile candidate part preserves independent duplicate and role protections. Unchanged R9 source triples are not claimed newly re-reviewed. Lookup failures are not absence evidence.', scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=result['counts'], sha256=sha(output))))
    assert not issues, 'Preserved literal-binding failures; no scientific inputs/native changed'


if __name__ == '__main__':
    main()

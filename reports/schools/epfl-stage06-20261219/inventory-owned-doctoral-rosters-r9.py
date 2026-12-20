"""Inventory all registered institutional doctoral rosters against R9; admit nothing."""
import collections
import hashlib
import json
import re
import runpy
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
OUT = BASE / 'owned-doctoral-roster-inventory.r9.json'
H = runpy.run_path(str(BASE / 'recall_evidence.py'))
W = runpy.run_path(str(BASE / 'r9-recall-work.py'))
CURRENT = {'PhD Students', 'Doctorant·es actuel·les'}


def main():
    assert Path(P.CODE).resolve() == (BASE / 'candidate').resolve()
    assert not OUT.exists(), 'Preserve every inventory attempt'
    native = R._students('epfl')
    pis = R._pis('epfl')
    rows = []
    unresolved = []
    seen = set()
    for pi in sorted(p['pi'] for p in pis):
        for binding in H['by'].get(pi, []):
            url = binding.get('url') or ''
            if 'people.epfl.ch/' not in url:
                continue
            source = binding.get('source') or {}
            for src in [source] + source.get('snapshots', []):
                sha = src.get('sha256')
                if src.get('status') != 200 or not sha or (pi, url, sha) in seen:
                    continue
                seen.add((pi, url, sha))
                version = H['original'](url, sha)
                if not version:
                    unresolved.append(dict(pi=pi, url=url, sha256=sha, status='helper_original_unrecovered_not_absence'))
                    continue
                assert hashlib.sha256(version['raw']).hexdigest() == sha
                blocks = W['blocks'](version)
                if not blocks:
                    continue
                soup = BeautifulSoup(version['raw'], 'html.parser')
                owner = [h.get_text(' ', strip=True) for h in soup.select('h1')]
                block_rows = []
                for heading, body in blocks:
                    if heading not in CURRENT:
                        continue
                    fragments = [x.strip(' ,') for x in ' '.join(body).split(',') if x.strip(' ,')]
                    bad = [x for x in fragments if re.search(r'Past PhD|Show all|\.\.\.|Other Students|Contact', x)]
                    if bad:
                        block_rows.append(dict(heading=heading, body=body, status='older_layout_needs_manual_boundary_read', unparsed=bad))
                        continue
                    block_rows.append(dict(heading=heading, names=fragments, quote=' '.join([heading] + body), unmatched=[n for n in fragments if not R.is_recorded(n, native.get(pi, []))], status='literal_inventory_not_admission'))
                if block_rows:
                    rows.append(dict(pi=pi, profile_owner_h1=owner, source=H['summary'](version), blocks=block_rows, qualification='Binding may point to another faculty profile. Owner, school, appointment year, stale-page and identity guards require whole-source review. No current date or student admission is approved by this inventory.'))
    summary = dict(pis=len(pis), registered_profile_contexts=len(seen), roster_versions=len(rows), roster_pis=len({r['pi'] for r in rows}), helper_unrecovered=len(unresolved), distinct_missing_candidates=len({(r['pi'], n) for r in rows for b in r['blocks'] for n in b.get('unmatched', [])}))
    helpers = {name: hashlib.sha256((BASE / name).read_bytes()).hexdigest() for name in ('read_sources.py', 'recall_evidence.py', 'r9-recall-work.py', 'research.json')}
    payload = dict(school='epfl', status='source_inventory_only', binds=R.bindings('epfl'), helper_input_hashes=helpers, summary=summary, rosters=rows, unresolved_originals=unresolved, scientific_inputs_changed=False)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(summary))
    candidates = collections.defaultdict(set)
    for row in rows:
        if row['source']['year'] not in (2025, 2026):
            continue
        for block in row['blocks']:
            candidates[row['pi']].update(block.get('unmatched', []))
    for pi, names in sorted(candidates.items()):
        if names:
            print(json.dumps(dict(pi=pi, unmatched=sorted(names)), ensure_ascii=False))


if __name__ == '__main__':
    main()

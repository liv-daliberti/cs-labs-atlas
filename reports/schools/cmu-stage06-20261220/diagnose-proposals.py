"""Read-only replay of CMU's frozen student proposals through the existing parser."""
import collections
import json
import os
from pathlib import Path
from unittest.mock import patch

import atlas_paths as P
import labpage_audit as L

out = Path(os.environ['CMU_DIAG_OUT'])
assert out.resolve().is_relative_to(P.SCRATCH.resolve()) and not out.exists()
old = json.loads(P.data('labpage-additions.json', 'cmu').read_text())['students']
pis = {p['pi']: p for p in json.loads(P.data('pis.json', 'cmu').read_text())}
students = json.loads(P.data('students.json', 'cmu').read_text())
kit = L.Kit('cmu')
groups = collections.defaultdict(list)
for row in old:
    groups[row['pi']].append(row)
results = []
with patch('requests.sessions.Session.send', side_effect=RuntimeError('Offline diagnosis: no network')):
    for pi, rows in sorted(groups.items()):
        p = pis[pi]
        urls = sorted({r['url'] for r in rows})
        held = [n for r in students.get(pi, []) for n in [r['name']] + (r.get('aliases') or [])]
        plan = dict(auto=urls, strict=True, pi_start=L.pi_start_year(p), pi_end=L.pi_left_year(p), pi_names=p.get('names') or [pi])
        try:
            candidates, unreadable = L.pm_candidates(kit, 'cmu', pi, plan, held)
        except Exception as exc:
            # A damaged or missing cached source is an explicit diagnosis blocker,
            # never evidence that the proposed person was absent from the lab.
            candidates = []
            unreadable = [dict(error=type(exc).__name__, detail=str(exc), urls=urls)]
        for row in rows:
            matches = [c for c in candidates if kit.names.fold(c['name']) == kit.names.fold(row['name'])]
            results.append(dict(pi=pi, name=row['name'], before=row,
                                current_candidates=[{k: c.get(k) for k in ['name', 'role', 'years', 'why', 'url', 'sha256', 'head', 'role_basis', 'years_basis']} for c in matches],
                                unreadable=unreadable, reproduced=bool(matches)))
        print(json.dumps(dict(pi=pi, old_rows=len(rows), parsed=len(candidates), unreadable=len(unreadable))), flush=True)
payload = dict(school='cmu', read_only=True, native_written=False, scientific_decisions_written=False,
               rows=results, counts=dict(old_rows=len(old), source_versions=len({(r['url'], r['sha256']) for r in old}),
                                        pis=len(groups), reproduced=sum(r['reproduced'] for r in results),
                                        unreproduced=sum(not r['reproduced'] for r in results)))
out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
print(json.dumps(payload['counts']), flush=True)

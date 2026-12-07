"""Remeasure named onboarding schools only and redraw the progress table; every other row keeps its own measurement.

The same recipe as refresh_onboarding.py --native, for the schools given. It writes report evidence only, next to this file.
usage: PYTHONPATH="$PWD/tools" "$CS_ATLAS_PY" reports/schools/easy-wins-20261126/refresh_partial.py tau tum uci uva
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import atlas_paths as P
import stage_gate as G

RECIPE = Path(__file__).resolve().parent


def main(keys):
    import refresh_onboarding as R
    commit = os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip()
    doc = json.loads((RECIPE / 'onboarding-snapshot.json').read_text())
    rows = {r['school']: r for r in doc['rows']}
    unknown = [k for k in keys if k not in rows]
    assert keys and not unknown, ('not an onboarding school', unknown)
    others = {k: json.dumps(r, sort_keys=True) for k, r in rows.items() if k not in keys}
    for key in keys:
        stamp, gates = dt.datetime.now(dt.timezone.utc).isoformat(), {}
        for stage in range(10):
            try:
                gate = G.evaluate(key, stage)
            except Exception as exc:
                gate = dict(stage=stage, gate='error', error=str(exc), items=[str(exc)])
            gates[str(stage)] = dict(gate, checked_at_utc=stamp, code_commit=commit)
        row = rows[key]
        row.update(gates=gates, checked_at_utc=stamp, code_commit=commit, native=R.measure_native(key, gates, RECIPE))
        row.setdefault('source_sha256', {}).update({name: hashlib.sha256(Path(p).read_bytes()).hexdigest()
                                                    for name, p in (row['native'].get('sources') or {}).items() if Path(p).is_file()})
        print(key, ', '.join(f'{s}: {g["gate"]}' for s, g in gates.items()), flush=True)
    stamp = dt.datetime.now(dt.timezone.utc)
    doc['latest_partial_refresh'] = dict(schools=list(keys), observed_at_utc=stamp.isoformat(), source='refresh_partial.py')
    assert others == {k: json.dumps(r, sort_keys=True) for k, r in rows.items() if k not in keys}
    (RECIPE / 'onboarding-snapshot.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')
    snapshot = json.loads((RECIPE / 'snapshot.json').read_text())
    snapshot.update(generated_at_utc=stamp.isoformat(), generated_at_eastern=stamp.astimezone(ZoneInfo('America/New_York')).isoformat(), main_commit=commit,
                    refresh_scope=dict(remeasured_schools=list(keys), note='Other scientific observations retain their recorded measurement times and source snapshots.'))
    (RECIPE / 'snapshot.json').write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + '\n')
    subprocess.run([sys.executable, str(RECIPE / 'render.py')], env=dict(os.environ, ATLAS_PROGRESS_OUT_DIR=str(RECIPE)), check=True)


if __name__ == '__main__':
    main(sys.argv[1:])

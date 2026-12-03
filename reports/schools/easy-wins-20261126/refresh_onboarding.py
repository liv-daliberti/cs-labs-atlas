"""Refresh the tracked onboarding cohort's gates without rebuilding scientific packages.

Use the project's configured PYTHONPATH and school-config root, as for refresh.py.
The initial cohort and display labels come from onboarding-snapshot.json. This command
writes that report only; run render.py afterwards to update the table and CSV.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import atlas_paths as P
import school_config as S
import stage_gate as G


def main():
    recipe = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=recipe / 'onboarding-snapshot.json')
    ap.add_argument('--out-dir', type=Path, default=Path(os.environ.get('ATLAS_PROGRESS_OUT_DIR', recipe)))
    ap.add_argument('--stages', type=int, nargs='+', default=[0, 1], choices=range(10))
    args = ap.parse_args()
    doc = json.loads(args.source.read_text())
    repo = recipe.parents[2]
    commit = os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(
        ['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    stamp = dt.datetime.now(dt.timezone.utc)
    stages = sorted({0, 1, *args.stages})
    keys = [row['school'] for row in doc['rows']]
    assert len(keys) == len(set(keys)), 'duplicate tracked school'
    for row in doc['rows']:
        key = row['school']
        gates = row.setdefault('gates', {})
        for stage in stages:
            try:
                gate = G.evaluate(key, stage)
            except Exception as exc:
                gate = dict(stage=stage, gate='error', error=str(exc), items=[str(exc)])
            gates[str(stage)] = dict(gate, checked_at_utc=stamp.isoformat(), code_commit=commit)
        row.update(checked_at_utc=stamp.isoformat(), code_commit=commit)
        paths = [(str((S.DIR / f'{key}.toml').relative_to(repo)), S.DIR / f'{key}.toml')]
        paths += [(P.rel_label(P.data(name, key)), P.data(name, key)) for name in ['rows.json', 'coverage.json']]
        paths += [(name, repo / name) for name in row.get('reviewed_manifests', [])]
        row['source_sha256'] = {label: hashlib.sha256(path.read_bytes()).hexdigest()
                                for label, path in paths if path.is_file()}
        print(key, ', '.join(f'{stage}: {gates[str(stage)]["gate"]}' for stage in stages), flush=True)
    doc.update(generated_at_utc=stamp.isoformat(),
               generated_at_eastern=stamp.astimezone(ZoneInfo('America/New_York')).isoformat(),
               code_commit=commit,
               all_stage_0_and_1_pass=all(row['gates'][str(stage)]['gate'] == 'pass'
                                        for row in doc['rows'] for stage in [0, 1]))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / 'onboarding-snapshot.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()

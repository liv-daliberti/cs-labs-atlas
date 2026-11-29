"""Submit bounded existing producers against this task's isolated Cambridge data."""
import argparse
import json
import subprocess
from pathlib import Path

import atlas_paths as P
import atlas_pipeline as AP

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('phase', choices=['identity', 'native'])
p.add_argument('--test-only', action='store_true')
a = p.parse_args()
repo = Path.cwd()
commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
if a.phase == 'identity':
    steps = [('dblp-ids', 'dblp_ids_school.py'), ('dblp-persons', 'dblp_dump_persons.py'), ('dblp-pages', 'dblp_dump_pages.py')]
    stages = [(name, 'school', f'PY $TOOLS/{script} {{school}}', 'project', 2, '16G', '00:59:00') for name, script in steps]
else:
    stages = [('census-refresh', 'school', 'PY $TOOLS/census_build.py {school}', 'project', 2, '16G', '00:59:00'),
              ('homes', 'school', 'PY $TOOLS/home_departments_school.py {school}', 'project', 2, '16G', '00:59:00'),
              ('build', 'school', 'PY $TOOLS/pi_hierarchy.py {school}', 'project', 3, '40G', '00:59:00')]
if a.test_only:
    for stage in stages:
        AP.submit('cambridge-prep-' + a.phase, ['cambridge'], stages=[stage], commit=commit, repo=repo, test_only=True)
else:
    jobs = AP.submit('cambridge-prep-' + a.phase, ['cambridge'], stages=stages, commit=commit, repo=repo, guard_preempt=True)
    receipt = dict(phase=a.phase, commit=commit, repo=str(repo), data_root=str(P.CODE), jobs=jobs)
    out = P.SCRATCH / 'cambridge-stage3-stage5-20261129' / (a.phase + '-jobs-' + commit[:12] + '.json')
    assert not out.exists()
    out.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))

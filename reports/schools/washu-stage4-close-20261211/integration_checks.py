"""Run required checks on the frozen Git worktree under snapshot orchestration."""
import json
import os
from pathlib import Path
import subprocess

root = Path(os.environ['SNAPSHOT_REPO']).resolve()
commit = os.environ['CS_ATLAS_SNAPSHOT_COMMIT']


def frozen():
    assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() == commit
    assert subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=no'], text=True).strip() == ''


frozen()
env = dict(os.environ)
for name, directory in (('TOOLS', 'tools'), ('TESTS', 'tests'), ('VENDOR', 'vendor'),
                        ('SCHOOL_CONFIGS', 'schools'), ('FULLTEXT_PUSH', 'fulltext-push'),
                        ('AI_WRITING', 'ai-writing')):
    env['CS_ATLAS_' + name] = str(root / directory)
# Tests run in the real, frozen checkout, including the Git-index hygiene tests.
# The outer Slurm process and its receipt retain the independent snapshot pin.
for name in ('CS_ATLAS_SNAPSHOT', 'CS_ATLAS_SNAPSHOT_COMMIT', 'SNAPSHOT_REPO'):
    env.pop(name, None)
out = Path(os.environ['CS_ATLAS_SCRATCH']) / 'og40-gap-source-20261211/washu' / ('integration-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
checks = []
for name, command in (
        ('test', ['bin/atlas', 'test']),
        ('lint', ['bin/atlas', 'lint']),
        ('charters', ['bin/atlas', 'charters']),
        ('vendor', ['bin/atlas', 'vendor', 'check', '--no-sources'])):
    with (out / (name + '.log')).open('x') as stream:
        result = subprocess.run(command, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    frozen()
    checks.append(dict(check=name, command=command, exit_code=result.returncode,
                       log=str(out / (name + '.log'))))
    print(name, result.returncode, flush=True)
receipt = dict(commit=commit, job=os.environ['SLURM_JOB_ID'], frozen_checkout=str(root),
               checks=checks, verdict='pass' if all(row['exit_code'] == 0 for row in checks) else 'fail',
               canonical_writes=False)
with (out / 'RECEIPT.json').open('x') as stream:
    stream.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt), flush=True)
raise SystemExit(0 if receipt['verdict'] == 'pass' else 1)

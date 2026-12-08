"""Verify the integrated code preserves the reviewed SEU producer path."""
import ast
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import stage_gate as G

producer = 'a0812fc9028cd8d1883f726764f46a5a36c424c9'
current = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
def git(*args):
    return subprocess.check_output(['git', '-C', str(source), *args])

changed = git('diff', '--name-only', producer, current, '--', 'tools', 'atlas_cli', 'vendor', 'schools').decode().splitlines()
assert changed == ['tools/pi_fulltext_affiliation.py'], changed
name = changed[0]
old = git('show', producer + ':' + name)
new = git('show', current + ':' + name)
before, after = ast.parse(old), ast.parse(new)
new_names = {'collections', 'datetime', 'retain_author_works', 'works_before_cutoff'}
assert not ({n.id for n in ast.walk(before) if isinstance(n, ast.Name)} & new_names)
removed = []
for tree in (before, after):
    if isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant):
        tree.body.pop(0)
after.body = [node for node in after.body if not (
    isinstance(node, ast.Import) and len(node.names) == 1 and node.names[0].name in {'collections', 'datetime'}
    or isinstance(node, ast.FunctionDef) and node.name in {'retain_author_works', 'works_before_cutoff'})]
works = next(n for n in after.body if isinstance(n, ast.FunctionDef) and n.name == 'works')
for node in works.body[:]:
    if isinstance(node, ast.If) and ast.dump(node.test) == ast.dump(ast.parse("'--snapshot-cutoff' in sys.argv", mode='eval').body):
        removed.append(ast.dump(node))
        works.body.remove(node)
assert len(removed) == 1
assert ast.dump(before) == ast.dump(after), 'Default code path changed'
assert '--snapshot-cutoff' not in sys.argv
gates = {str(i): G.evaluate('seu', str(i)) for i in range(6)}
assert all(g['gate'] == 'pass' and g.get('open', 0) == 0 and not any(g.get(k) for k in ('items', 'unwaived_items', 'waived_items', 'waiver')) for g in gates.values()), gates
receipt = dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), school='seu',
    producer_commit=producer, integration_commit=current, changed_controls=changed,
    changed_module_sha256=dict(producer=hashlib.sha256(old).hexdigest(), integrated=hashlib.sha256(new).hexdigest()),
    default_ast_identical_after_removing_only_opt_in_additions=True,
    new_globals_unused_by_original_code=True, optional_flag_absent=True,
    candidate_overlay=str(P.CODE), gates=gates, all_0_to_5_pass=True,
    delivery_runtime='Exact reviewed checkout 36037834c, without code-guard exceptions')
destination = Path(sys.argv[1])
assert not destination.exists(), destination
destination.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(destination, flush=True)

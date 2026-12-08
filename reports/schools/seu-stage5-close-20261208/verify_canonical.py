"""Read back canonical SEU outputs, strict gates, provenance and old facts."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_closeout as C
import stage_gate as G

task = P.SCRATCH / 'seu-stage5-close-20261208'
candidate = task / 'broad-native-32786613'
applied = json.loads((task / 'promotion/applied.json').read_text())
assert applied['applied'] and P.overlay_main() is None
out = task / 'root/canonical-verification'
out.mkdir()
for row in applied['unique_rows']:
    assert C.fingerprint(row['destination']) == row['after'], row['name']
    if row['before'] is not None:
        assert C.fingerprint(task / 'promotion/before' / row['name']) == row['before'], row['name']
spec = importlib.util.spec_from_file_location('positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
before = F.facts(candidate / 'admitted')
after = F.facts(P.data('pis.json', 'seu').parent)
missing = {key: sorted(value - after[key]) for key, value in before.items() if value - after[key]}
assert not missing, missing
manifest = json.loads((candidate / 'native-output-manifest.json').read_text())
assert after == F.facts(Path(manifest['pis.json']['path']).parent)
now = dt.datetime.now(dt.timezone.utc).isoformat()
preserved = dict(recorded_at_utc=now, school='seu', canonical=True,
    all_admitted_facts_preserved=True, before={k: len(v) for k, v in before.items()},
    after={k: len(v) for k, v in after.items()}, missing=missing,
    all_native_hashes_exact=True, all_unique_original_backups_exact=True,
    cache_preservation_rechecked=applied['checks']['cache_preservation_rechecked'])
(out / 'canonical-preservation.json').write_text(json.dumps(preserved, ensure_ascii=False, indent=2) + '\n')
gates = {str(i): G.evaluate('seu', str(i)) for i in range(6)}
assert all(g['gate'] == 'pass' and g.get('open', 0) == 0 and not any(g.get(k) for k in ('items', 'unwaived_items', 'waived_items', 'waiver')) for g in gates.values()), gates
(out / 'canonical-gates.json').write_text(json.dumps(dict(recorded_at_utc=now, school='seu', canonical=True, gates=gates, all_0_to_5_pass=True), ensure_ascii=False, indent=2) + '\n')
report = json.loads(P.data('report.json', 'seu').read_text())
assert report['provenance']['code']['commit'] == applied['checks']['producer_commit']
delivery = dict(recorded_at_utc=now, school='seu', applied=True,
    source_audit_landing_commit=subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip(),
    original_frozen_plan_sha256=hashlib.sha256((task / 'promotion/plan.json').read_bytes()).hexdigest(),
    exact_apply_receipt=applied, producer_provenance_preserved=True,
    all_0_to_5_pass=True, all_admitted_facts_preserved=True)
(out / 'canonical-delivery.json').write_text(json.dumps(delivery, ensure_ascii=False, indent=2) + '\n')
print('CANONICAL_SEU_VERIFIED', report['counts'], out, flush=True)

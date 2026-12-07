"""Draw the actual frozen owned-per-work class in a separate private overlay."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / os.environ.get('ATLAS_PKU_AUDIT_DIR', 'current-owned-twelve-audit')
OVERLAY = OUT / 'overlay'
SOURCE = Path(os.environ['CS_ATLAS_TOOLS']).parent
EXPECTED = int(os.environ.get('ATLAS_PKU_EXPECTED_OWNED_CASES', '12'))
assert not OUT.exists(), 'Fresh immutable draw only'
OUT.mkdir()
O.build('pku', OVERLAY, worktree=Path(os.environ['SNAPSHOT_REPO']), private=True)
for folder in {O.out_part(OVERLAY, 'pku', 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=OVERLAY).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
for source_dir, target_dir in [(P.school_part('pku', 'reviewed', root=SOURCE, layout='split'), O.out_part(OVERLAY, 'pku', 'reviewed', layout=O.layout_of())),
                               (P.data('census-overrides.json', root=SOURCE, layout='split').parent, P.data('census-overrides.json', root=OVERLAY).parent)]:
    for source in source_dir.rglob('*'):
        if source.is_file():
            target = target_dir / source.relative_to(source_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
stock_ids = O.out_part(ROOT / 'reviewed-twelve-sun-overlay', 'pku', 'derived', layout=O.layout_of()) / 'dblp-ids.json'
expected_ids = O.out_part(ROOT / 'protocol-refresh' / 'overlay', 'pku', 'derived', layout=O.layout_of()) / 'dblp-ids.json'
assert stock_ids.read_bytes() == expected_ids.read_bytes()
shutil.copy2(stock_ids, O.out_part(OVERLAY, 'pku', 'derived', layout=O.layout_of()) / 'dblp-ids.json')
audit = O.out_part(OVERLAY, 'pku', 'reviewed', layout=O.layout_of()) / 'audit-identity.json'
assert audit.resolve().is_relative_to(OVERLAY.resolve()) and not audit.is_symlink()
if audit.exists():
    shutil.copy2(audit, OUT / 'historical-canonical-audit-not-current.json')
    audit.unlink()
env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
           CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
           CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
           CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'))
subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / 'census_build.py'), 'pku'], env=env, check=True)
code = """import hashlib,json,sys;from pathlib import Path
import stage_audit as A,stage_gate as G,census_overrides as CO,atlas_paths as P
out=Path(sys.argv[1]);pop=A.population('pku','identity')
assert len(pop)==int(sys.argv[2]) and all(f.get('owned_per_work_only') for _,f in pop.values()), 'Inspect actual changed population; do not force the expected class size'
draw=A.draw('pku','identity','codex-pku-stage5-20261206',redraw=True)
assert set(draw['sample'])==set(pop) and draw['reviewer'] is None and not draw['verdicts']
lists=json.loads(P.data('pi-publication-lists.json','pku').read_text());sec=CO.section('pku');pis={r['name']:r for r in G.pis_of('pku')}
cases=[dict(person=k,fingerprint=fp,stock_facts=facts,source_override=sec[k],credited_works=lists[k],census_person=pis[k])for k,(fp,facts)in sorted(pop.items())]
(out/'frozen-draw.json').write_text(json.dumps(draw,ensure_ascii=False,indent=2)+'\\n')
(out/'frozen-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\\n')
(out/'review-page.md').write_text(A.review_page('pku','identity'))
print('ACTUAL_OWNED_CLASS_DRAW',draw['seed'],draw['sample_hash'],draw['population'],flush=True)
"""
subprocess.run([sys.executable, '-u', '-c', code, str(OUT), str(EXPECTED)], env=env, check=True)
draw = json.loads((OUT / 'frozen-draw.json').read_text())
old_overlay = P.SCRATCH / 'stage5-pku-fixed11-independent-20261206' / 'overlay'
old_path = O.out_part(old_overlay, 'pku', 'reviewed', layout='split') / 'audit-identity.json'
if EXPECTED == 13:
    old_path = SOURCE / 'reports/schools/pku-actual12-review-20261206/signed-audit-identity.json'
old = json.loads(old_path.read_text())
comparison = {k: dict(before=fp, current=draw['population'].get(k), unchanged=draw['population'].get(k) == fp) for k, fp in old['population'].items()}
receipt = dict(source_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], private_overlay=str(OVERLAY),
               draw_path=str(OUT / 'frozen-draw.json'), case_packet_path=str(OUT / 'frozen-cases.json'),
               seed=draw['seed'], sample_hash=draw['sample_hash'], population=draw['population'],
               actual_case_count=len(draw['population']), previous_signed_audit=str(old_path),
               population_sha256=hashlib.sha256(json.dumps(draw['population'], sort_keys=True).encode()).hexdigest(),
               source_files={str(p.relative_to(OVERLAY)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in O.out_part(OVERLAY, 'pku', 'reviewed', layout=O.layout_of()).rglob('*') if p.is_file()},
               code_review_versions={name: hashlib.sha256((SOURCE / name).read_bytes()).hexdigest()
                                     for name in ['tools/stage_audit.py', 'tools/stage_gate.py', 'tools/census_overrides.py', 'tools/pihier/names.py']},
               previous_population_comparison=comparison, previous_audit_carried_forward=False,
               reviewer=None, verdicts=[], status='Fresh actual stock draw only; genuine independent review pending')
(OUT / 'draw-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('FRESH_CLASS_PACKET_READY', str(OUT), flush=True)

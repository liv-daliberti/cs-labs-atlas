"""Plan/apply exact passing native outputs whose reviewed inputs are integrated."""
import argparse,datetime as dt,hashlib,json,shutil,subprocess
from pathlib import Path
import atlas_paths as P
import overlay_root as O
import school_closeout as C
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('school');parser.add_argument('batch');act=parser.add_mutually_exclusive_group(required=True);act.add_argument('--plan',action='store_true');act.add_argument('--apply',action='store_true');a=parser.parse_args()
assert P.overlay_main() is None
root=P.SCRATCH/'first40-stage05-20261203';evidence=root/a.batch/a.school;output=root/('promotion-'+a.school+'-'+a.batch);output.mkdir(exist_ok=True)
seal=json.loads((evidence/'repair-input-seal.json').read_text());receipt=json.loads((evidence/'repair-output-receipt.json').read_text());gates=json.loads((evidence/'repair-gates.json').read_text())
assert receipt['canonical_unchanged'] and not receipt['changed_inputs'] and gates['all_0_to_5_pass']
assert all(gates['gates'][str(i)]['gate']=='pass' for i in range(6))
# An integrated replay accepts no native/source-tool differences.
changed=subprocess.check_output(['git','diff','--name-only',seal['code_commit'],'HEAD','--','tools'],text=True).splitlines();assert not changed,('Code changed; replay current integrated native before delivery',changed)
repaired={str(P.data(n,a.school)):r['sha256'] for n,r in seal['reviewed_patches'].items()};specs=C.input_specs(a.school)
for filename,original in seal['canonical_inputs'].items():
 p=Path(filename)
 if p.name==a.school+'.toml' and 'atlas-code-' in filename:p=P.SCHOOL_CONFIGS/p.name
 content=specs.get(str(p),{}).get('content','sha256' in (original or {}));actual=C.fingerprint(p,content)
 if str(p) in repaired:assert actual and actual.get('sha256')==repaired[str(p)],('Reviewed inputs not integrated',p)
 else:assert actual==original,('Canonical input changed since native replay',p)
overlay=Path(seal['overlay']);baseline=json.loads((overlay/O.RECEIPT).read_text());current=O.main_hashes(P.CODE,a.school,layout=O.layout_of());rows=[]
for name,fingerprint in receipt['outputs'].items():
 if fingerprint is None:continue
 source=O.out_part(overlay,a.school,'derived',layout=O.layout_of())/name;target=P.data(name,a.school)
 assert overlay.resolve() in source.resolve().parents and C.fingerprint(source)==fingerprint
 relative=str(target.relative_to(P.CODE.parent)) if O.layout_of()=='school' else str(target.relative_to(P.CODE))
 assert current.get(relative)==baseline.get(relative),('Canonical derived bytes changed',target)
 rows.append(dict(school=a.school,name=name,source=str(source),destination=str(target),before=C.fingerprint(target),after=fingerprint))
for name,source_row in seal.get('bibliography_sources',{}).items():
 source=Path(source_row['path']);target=P.data(name,a.school);assert C.fingerprint(source)==source_row['fingerprint']
 assert C.fingerprint(target,False)==seal['canonical_inputs'][str(target)]
 rows.append(dict(school=a.school,name=name,source=str(source),destination=str(target),before=C.fingerprint(target),after=source_row['fingerprint']))
checks=dict(school=a.school,producer_commit=seal['code_commit'],native_tool_differences=changed,reviewed_sha256=repaired,input_seal_sha256=hashlib.sha256((evidence/'repair-input-seal.json').read_bytes()).hexdigest(),output_receipt_sha256=hashlib.sha256((evidence/'repair-output-receipt.json').read_bytes()).hexdigest())
destination=output/('applied.json' if a.apply else 'plan.json');assert not destination.exists()
if a.apply:
 frozen=json.loads((output/'plan.json').read_text());assert rows==frozen['rows'] and checks==frozen['checks'],'Frozen delivery plan changed'
 for row in rows:
  assert C.fingerprint(row['source'])==row['after'] and C.fingerprint(row['destination'])==row['before'];assert not (output/'before'/a.school/row['name']).exists()
 for row in rows:
  source,target=Path(row['source']),Path(row['destination']);backup=output/'before'/a.school/row['name'];backup.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():shutil.copy2(target,backup);assert C.fingerprint(backup)==row['before']
  temporary=target.with_name(target.name+'.first40-stage5-delivery');assert not temporary.exists();shutil.copyfile(source,temporary);temporary.replace(target);assert C.fingerprint(target)==row['after']
destination.write_text(json.dumps(dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),applied=a.apply,rows=rows,checks=checks),indent=2)+'\n');print(destination)

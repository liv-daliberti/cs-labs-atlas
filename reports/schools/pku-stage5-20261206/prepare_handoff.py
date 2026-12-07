"""Prepare a read-only exact PKU promotion plan after clean native verification."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
import atlas_paths as P
import school_closeout as C
import pi_coverage as PC
import overlay_root as O

a=argparse.ArgumentParser(description=__doc__)
a.add_argument('--native-dir',type=Path,required=True)
a.add_argument('--out',type=Path,required=True)
args=a.parse_args()
assert not args.out.exists(), 'Handoff history is immutable'
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
run=args.native_dir
seal=read(run/'input-seal.json');pres=read(run/'preservation.json');gates=read(run/'gates.json')
assert seal['code_commit']==pres['code_commit']
assert set(gates)=={str(i) for i in range(6)} and all(not g['items'] for g in gates.values()), 'All actual0–5 gates must be clean'
for flag in ['canonical_unchanged','all_private_native_inputs_unchanged','all_admitted_facts_preserved','all_previous_private_positive_facts_preserved']:
    assert pres[flag], flag
assert not pres['new_anchor_authorization']['unreviewed']
assert len(pres['approved_faculty_period_updates'])==1
assert pres['approved_faculty_period_updates'][0]['person']=='马宇飞'
assert pres['approved_faculty_period_updates'][0]['receipt_sha256']=='036369c381ff07d38fd2b13f74ff7d1a8a9df609fa223347d39e1fd30ba38ffb'
changed=[p for p,old in seal['canonical_inputs'].items() if C.fingerprint(p,'sha256' in (old or {}))!=old]
# A removed producer snapshot charter is verified against the same pinned charter,
# rather than misreported as changed actual school input.
snapshot_charters=[p for p in changed if p.startswith(('/tmp/atlas-code-', '/dev/shm/atlas-code-')) and p.endswith('/schools/pku.toml')]
for p in snapshot_charters:
    assert not Path(p).exists(), 'Existing producer snapshot charter changed unexpectedly'
    assert seal['canonical_inputs'][p]['sha256']==sha(P.SCHOOL_CONFIGS/'pku.toml')
changed=[p for p in changed if p not in snapshot_charters]
assert not changed, ('Canonical state changed before deliberate root promotion',changed)
overlay=Path(seal['overlay'])
manual_scientific_changed=[rel for rel,old in seal['private_scientific_inputs'].items() if sha(overlay/rel)!=old['sha256']]
assert not manual_scientific_changed, ('Explicit before-native scientific SHA seal changed',manual_scientific_changed)
derived_preimages=read(overlay/'main-derived.sha256.json')
cached_ids_preimages={rel:h for rel,h in derived_preimages.items() if rel.endswith('/derived/dblp-ids.json')}
assert len(cached_ids_preimages)==1
cached_ids_expected=next(iter(cached_ids_preimages.values()))
assert sha(Path(P.data('dblp-ids.json','pku')))==cached_ids_expected, 'Canonical cached DBLP IDs changed since the pre-prepare SHA receipt'
coverage=read(O.out_part(overlay,'pku','reviewed',layout=O.layout_of())/'lab-coverage-reasons.json')
coverage_checks={n:PC.reason_ok(SimpleNamespace(reasons=coverage),n,('papers',)) for n,r in coverage.items() if r.get('papers')}
assert coverage_checks and all(coverage_checks.values()), ('Unrecognized bounded papers evidence',coverage_checks)
assert pres['stock_bounded_papers_reason_checks']==coverage_checks
package_names=['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json']
input_parts={'census-faculty.json':'derived','home-departments-school.json':'derived','dblp-ids.json':'derived','dblp-dump-persons-school.json.gz':'raw','dblp-recovered.jsonl.gz':'work'}
input_names=list(input_parts)
plan=[]
for name in package_names+input_names:
    target=Path(P.data(name,'pku'))
    src=run/'package'/name if name in package_names else O.out_part(overlay,'pku',input_parts[name],layout=O.layout_of())/target.name
    assert src.is_file() and src.resolve()!=target.resolve()
    if name in package_names: assert sha(src)==sha(O.out_part(overlay,'pku','derived',layout=O.layout_of())/name)
    plan.append(dict(name=name,source=str(src),sha256=sha(src),bytes=src.stat().st_size,target=str(target),target_preimage_sha256=sha(target),target_preimage_fingerprint=C.fingerprint(target,True)))
reviewed=O.out_part(overlay,'pku','reviewed',layout=O.layout_of())
source_files={str(p.relative_to(overlay)):sha(p) for p in reviewed.rglob('*') if p.is_file()}
audit=reviewed/'audit-identity.json'
manifest=dict(school='pku',native_code_commit=seal['code_commit'],source_branch='agent/pku-stage5-20261206',native_directory=str(run),overlay=str(overlay),verification_files={str(run/n):sha(run/n) for n in ['input-seal.json','gates.json','preservation.json']},current_identity_audit_sha256=sha(audit),stock_bounded_papers_reason_checks=coverage_checks,all_actual_gates0_through5_clean=True,canonical_inputs_still_unchanged=True,canonical_inputs=seal['canonical_inputs'],frozen_reviewed_file_hashes=source_files,planned_copies=plan,canonical_writes=[],promotion_owner='root only, after coordinating source integration and landing lock',required_order=['Integrate all PKU scientific source changes and immutable review/audit history from the branch; retain the exact current19 audit bytes.','Compare every canonical reviewed source file with frozen_reviewed_file_hashes; compare each planned target to its preimage and each source to its pinned SHA; abort on any unaccounted difference.','With root owning the landing/promotion window, copy only these10 planned artifacts via same-directory temporary files and atomic replacement; preserve prior canonical files/receipts. Do not copy raw stores or refresh snapshots.','Run actual canonical stage_gate.evaluate(pku,0..5); require every items list empty, validate all original and previous-private positive fact subsets and exact approved Yufei-only period addition, then record deliberate before/after canonical hashes.','Update the root-owned results/table with these actual canonical findings and package counts; commit the complete PKU source/result/report handoff.'])
manifest['explicit_scientific_input_postguard']=dict(before_native_seal=seal['private_scientific_inputs'],all_unchanged=True,changed=[],canonical_cached_dblp_ids_preprepare_sha256=cached_ids_expected,canonical_cached_dblp_ids_unchanged=True,source_receipt=str(overlay/'main-derived.sha256.json'),qualification='Additional exact comparisons to existing producer-before SHA records cover cached DBLP IDs beyond the stock registered guard; no input changed or native product reused across changed evidence.')
manifest['removed_producer_snapshot_charter_checks']=[dict(removed_job_artifact=p,pinned_sha256=seal['canonical_inputs'][p]['sha256'],actual_canonical_charter=str(P.SCHOOL_CONFIGS/'pku.toml'),actual_canonical_sha256=sha(P.SCHOOL_CONFIGS/'pku.toml'),same_bytes=True) for p in snapshot_charters]
manifest['all_actual_gate_items']={stage:g['items'] for stage,g in gates.items()}
manifest['original_admitted_fact_counts']={kind:dict(before=v['before'],after=v['after'],missing=len(v['missing']),added=len(v['added'])) for kind,v in pres['preservation'].items()}
manifest['latest_previous_positive_fact_counts']={kind:dict(before=v['before'],after=v['after'],missing=len(v['missing']),added=len(v['added'])) for kind,v in pres['previous_private_positive_fact_preservation'].items()}
manifest['latest_previous_positive_overlay']=pres['previous_private_positive_overlay']
manifest['all_latest_name_forms_verified_before_native']=pres['latest_previous_name_forms_preserved_before_native']
manifest['sole_approved_faculty_period_update']=pres['approved_faculty_period_updates']
manifest['handoff_recipe_sha256']=sha(Path(__file__))
manifest['handoff_recipe']=str(Path(__file__).resolve())
repo=Path(__file__).resolve().parents[3]
manifest['handoff_commit']=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
manifest['merge_base_with_main']=subprocess.check_output(['git','-C',str(repo),'merge-base','HEAD','main'],text=True).strip()
manifest['integration_commits_in_order']=subprocess.check_output(['git','-C',str(repo),'log','--reverse','--format=%H','main..HEAD'],text=True).splitlines()
manifest['changed_paths']=subprocess.check_output(['git','-C',str(repo),'diff','--name-only','main...HEAD'],text=True).splitlines()
assert all(p.startswith(('hierarchy/pku/','reports/schools/pku-')) for p in manifest['changed_paths']), 'Non-PKU integration path'  # route-ok: tracked Git scope check, not per-school data access
manifest['scientific_source_paths']=[p for p in manifest['changed_paths'] if p.startswith('hierarchy/')]
manifest['immutable_review_history']=['reports/schools/pku-actual12-review-20261206','reports/schools/pku-actual13-review-20261206','reports/schools/pku-owned18-final-review-20261206','reports/schools/pku-combined-successor-owned-review-20261207','reports/schools/pku-corrected19-frame-review-20261207']
args.out.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print('READ_ONLY_ROOT_HANDOFF_READY',str(args.out),sha(args.out),len(plan),flush=True)

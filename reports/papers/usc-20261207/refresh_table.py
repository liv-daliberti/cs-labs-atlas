"""Remeasure only USC and retain all other recorded school observations."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
import runpy
from pathlib import Path
from zoneinfo import ZoneInfo

import atlas_paths as P
import stage_gate as G
import paper_code as PC

OUT=Path(os.environ['USC_REPORT'])
RECIPE=Path(os.environ['USC_TABLE_DIR'])
KEY='usc'

def load_json(path):return json.loads(Path(path).read_text())

def main():
    # Use the existing measurement recipe, evaluating only USC and
    # retaining every other school's recorded scientific observations unchanged.
    spec = importlib.util.spec_from_file_location('usc_progress_recipe', RECIPE / 'refresh_onboarding.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prior = {r['school']: r for r in load_json(RECIPE/'snapshot-ranked.json')['rows']}
    doc = load_json(RECIPE / 'onboarding-snapshot.json')
    others = {r['school']: json.dumps(r, sort_keys=True) for r in doc['rows'] if r['school'] != KEY}
    row = next(r for r in doc['rows'] if r['school'] == KEY)
    stamp = dt.datetime.now(dt.timezone.utc).isoformat()
    gates = {}
    for stage in range(10):
        try:
            gate = G.evaluate(KEY, stage)
        except Exception as exc:
            gate = dict(stage=stage, gate='error', error=str(exc), items=[str(exc)])
        gates[str(stage)] = dict(gate, checked_at_utc=stamp,
                                 code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'))
    row.update(gates=gates, checked_at_utc=stamp, code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'))
    row['native'] = module.measure_native(KEY, gates, RECIPE)
    row.setdefault('source_sha256', {}).update({label: hashlib.sha256(Path(path).read_bytes()).hexdigest()
                            for label, path in row['native']['sources'].items() if Path(path).is_file()})
    for name in ['identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']:
        path = P.data(name, KEY)
        row['source_sha256'][P.rel_label(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    doc['latest_partial_refresh'] = dict(schools=[KEY], observed_at_utc=stamp, source=str(OUT/'result.json'))
    assert others == {r['school']: json.dumps(r, sort_keys=True) for r in doc['rows'] if r['school'] != KEY}
    (RECIPE/'onboarding-snapshot.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False)+'\n')
    snapshot = load_json(RECIPE/'snapshot.json')
    snapshot.update(generated_at_utc=stamp,
                    generated_at_eastern=dt.datetime.fromisoformat(stamp).astimezone(ZoneInfo('America/New_York')).isoformat(),
                    main_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
                    refresh_scope=dict(remeasured_schools=[KEY], note='Other scientific observations retain their recorded measurement times and source snapshots.'))
    (RECIPE/'snapshot.json').write_text(json.dumps(snapshot, indent=2, ensure_ascii=False)+'\n')
    # The shared renderer normally recounts every school's paper/code observations.
    # This partial refresh keeps the other60 recorded observations exactly as read.
    original_progress=PC.progress
    original_out=os.environ.get('ATLAS_PROGRESS_OUT_DIR')
    PC.progress=lambda school: original_progress(school)if school==KEY else prior[school]['paper_code']
    os.environ['ATLAS_PROGRESS_OUT_DIR']=str(RECIPE)
    try:
        runpy.run_path(str(RECIPE/'render.py'),run_name='__main__')
    finally:
        PC.progress=original_progress
        if original_out is None:os.environ.pop('ATLAS_PROGRESS_OUT_DIR',None)
        else:os.environ['ATLAS_PROGRESS_OUT_DIR']=original_out
    after={r['school']:r for r in load_json(RECIPE/'snapshot-ranked.json')['rows']}
    stable=lambda row:{k:v for k,v in row.items()if k!='rank'}
    retained=[school for school in prior if school!=KEY]
    assert len(retained)==60
    assert all(stable(prior[school])==stable(after[school])for school in retained),'Another school observation changed'
    assert others == {r['school']:json.dumps(r,sort_keys=True)for r in load_json(RECIPE/'onboarding-snapshot.json')['rows']if r['school']!=KEY}
    (OUT/'table-preservation.json').write_text(json.dumps(dict(remeasured_school=KEY,other_scientific_observations_preserved=len(retained),other_onboarding_rows_preserved=len(others),rank_positions_may_change=True),indent=2)+'\n')
    (OUT/'integration-table-row.md').write_text('\n'.join(line for line in (RECIPE/'table.md').read_text().splitlines() if '| USC |' in line)+'\n')

if __name__=='__main__':main()

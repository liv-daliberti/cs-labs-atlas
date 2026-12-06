"""Validate Tel Aviv additions, flag every discovery row and refresh its table row."""
import collections
import csv
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import atlas_paths as P
import stage_gate as G
from pihier.common import norm_title, ndoi

OUT = Path(os.environ['TAU_REPORT'])
RECIPE = Path(os.environ['TAU_TABLE_DIR'])
KEY = 'tau'


def load_json(path):
    return json.loads(Path(path).read_text())


def papers(path):
    return [json.loads(line) for line in gzip.open(path, 'rt') if line.strip()]


def main():
    before = OUT / 'native-before-integration'
    old_pis = load_json(before / 'pis.json')
    pis = load_json(P.data('pis.json', KEY))
    old_rows = papers(before / 'lab_papers.jsonl.gz')
    native = papers(P.data('lab_papers.jsonl.gz', KEY))
    assert {p['pi'] for p in pis} == {p['pi'] for p in old_pis} and len(pis) == 108
    old_keys = {(r['pi'], r.get('oa'), r.get('work')) for r in old_rows}
    new_keys = {(r['pi'], r.get('oa'), r.get('work')) for r in native}
    assert old_keys <= new_keys, ('Original paper links removed', old_keys - new_keys)
    assert load_json(before / 'students.json') == load_json(P.data('students.json', KEY))
    assert papers(before / 'student_papers.jsonl.gz') == papers(P.data('student_papers.jsonl.gz', KEY))
    by_oa, by_doi, by_title = {}, collections.defaultdict(list), collections.defaultdict(list)
    by_pi = {p['pi']: p for p in pis}
    for r in native:
        by_oa[(r['pi'], r.get('oa'))] = r
        if r.get('doi'):
            by_doi[(r['pi'], ndoi(r['doi']))].append(r)
        by_title[(r['pi'], norm_title(r['title']), r['year'])].append(r)
    with (OUT / 'papers.csv').open() as f:
        discoveries = list(csv.DictReader(f))
    states = collections.Counter()
    for r in discoveries:
        match = by_oa.get((r['pi'], r['openalex']))
        matches = [match] if match else by_doi.get((r['pi'], ndoi(r['doi'])), []) if r['doi'] else []
        p = by_pi[r['pi']]
        flags = []
        if matches:
            status = 'admitted_native'
        else:
            status = 'flagged_not_admitted'
            if r['author_id'] in p.get('notOpenAlex', []):
                flags.append('rejected_namesake_author_cluster')
            elif r['author_id'] in p.get('mixedOpenAlex', []):
                flags.append('mixed_author_cluster_requires_per_work_identity')
            elif r['author_id'] not in set(p['reviewedOpenAlex'] + p['oaAuthorIds'] + p['dblp']):
                flags.append('identity_not_bound_for_this_source_record')
            if r['affiliation_status'] != 'tau_authorship':
                flags.append('tau_affiliation_not_established_by_bibliography')
            if int(r['year']) not in {x['year'] for x in p.get('listings', [])}:
                flags.append('appointment_year_requires_existing_period_or_listing_proof')
            if len(norm_title(r['title'])) >= 30 and any(by_title.get((r['pi'], norm_title(r['title']), int(r['year']) + offset)) for offset in [-1, 0, 1]):
                flags.append('possible_other_version_of_admitted_paper')
            if not flags:
                flags.append('not_admitted_by_existing_type_identity_affiliation_or_date_guards')
        r['integration_status'] = status
        r['review_flags'] = '; '.join(flags)
        r['native_work_ids'] = '; '.join(str(x.get('oa') or x.get('work') or '') for x in matches)
        states[status] += 1
    with (OUT / 'papers-flagged.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(discoveries[0]))
        writer.writeheader()
        writer.writerows(discoveries)
    assert len(discoveries) == sum(states.values()) == load_json(OUT/'receipt.json')['pi_paper_records']
    summary = dict(school=KEY, pi_count_before=len(old_pis), pi_count_after=len(pis),
                   pi_paper_links_before=len(old_rows), pi_paper_links_after=len(native),
                   new_pi_paper_links=len(new_keys-old_keys), original_links_preserved=len(old_keys),
                   labs_with_papers_before=sum(bool(p['counts']['labPapers']) for p in old_pis),
                   labs_with_papers_after=sum(bool(p['counts']['labPapers']) for p in pis),
                   unique_native_works=len({r.get('oa') or r.get('work') for r in native}),
                   discovery_flags=dict(states), all_students_and_links_preserved=True,
                   code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
                   completed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (OUT / 'integration-result.json').write_text(json.dumps(summary, indent=2)+'\n')
    # Use the existing measurement recipe, evaluating only Tel Aviv and
    # retaining every other school's recorded scientific observations unchanged.
    spec = importlib.util.spec_from_file_location('nw_progress_recipe', RECIPE / 'refresh_onboarding.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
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
    doc['latest_partial_refresh'] = dict(schools=[KEY], observed_at_utc=stamp, source=str(OUT/'integration-result.json'))
    assert others == {r['school']: json.dumps(r, sort_keys=True) for r in doc['rows'] if r['school'] != KEY}
    (RECIPE/'onboarding-snapshot.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False)+'\n')
    snapshot = load_json(RECIPE/'snapshot.json')
    snapshot.update(generated_at_utc=stamp,
                    generated_at_eastern=dt.datetime.fromisoformat(stamp).astimezone(ZoneInfo('America/New_York')).isoformat(),
                    main_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
                    refresh_scope=dict(remeasured_schools=[KEY], note='Other scientific observations retain their recorded measurement times and source snapshots.'))
    (RECIPE/'snapshot.json').write_text(json.dumps(snapshot, indent=2, ensure_ascii=False)+'\n')
    env = dict(os.environ, ATLAS_PROGRESS_OUT_DIR=str(RECIPE))
    subprocess.run([str(P.PY), str(RECIPE/'render.py')], env=env, check=True)
    (OUT/'integration-table-row.md').write_text('\n'.join(line for line in (RECIPE/'table.md').read_text().splitlines() if '| Tel Aviv |' in line)+'\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()

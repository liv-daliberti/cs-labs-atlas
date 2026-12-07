"""Validate Stony Brook additions, flag every discovery row and refresh its table row."""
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
from pihier.periods import contains

OUT = Path(os.environ['STONYBROOK_REPORT'])
RECIPE = Path(os.environ['STONYBROOK_TABLE_DIR'])
KEY = 'stonybrook'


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
    trial_path = Path(load_json(OUT/'trial-validation.json')['files'][KEY+' lab_papers']['file'])
    assert trial_path.resolve().is_relative_to(Path(os.environ['STONYBROOK_PRIVATE_ROOT']).resolve())
    trial = papers(trial_path)
    paper_key = lambda r: (r['pi'], r.get('oa'), r.get('work'), r['year'], ndoi(r.get('doi')))
    assert {paper_key(r) for r in native} == {paper_key(r) for r in trial}, 'Canonical paper identities differ from the frozen passing trial'
    assert {p['pi'] for p in pis} == {p['pi'] for p in old_pis} and len(pis) == len(old_pis) > 0
    old_keys = {(r['pi'], r.get('oa'), r.get('work')) for r in old_rows}
    new_keys = {(r['pi'], r.get('oa'), r.get('work')) for r in native}
    ids={(r['pi'],r.get('oa')) for r in native if r.get('oa')}|{(r['pi'],e.get('oa')) for r in native for e in r.get('editions',[]) if e.get('oa')}
    assert all((r['pi'],r['oa']) in ids if r.get('oa') else (r['pi'],r.get('oa'),r.get('work')) in new_keys for r in old_rows), 'Original association missing from native records and editions'
    assert load_json(before / 'students.json') == load_json(P.data('students.json', KEY))
    assert papers(before / 'student_papers.jsonl.gz') == papers(P.data('student_papers.jsonl.gz', KEY))
    by_oa, by_doi, by_title = {}, collections.defaultdict(list), collections.defaultdict(list)
    by_pi = {p['pi']: p for p in pis}
    for r in native:
        by_oa[(r['pi'], r.get('oa'))] = r
        for e in r.get('editions',[]):
            if e.get('oa'):by_oa[(r['pi'],e['oa'])]=r
        if r.get('doi'):
            by_doi[(r['pi'], ndoi(r['doi']))].append(r)
        by_title[(r['pi'], norm_title(r['title']), r['year'])].append(r)
    with (OUT / 'papers.csv').open() as f:
        discoveries = list(csv.DictReader(f))
    # Include every native association, including initials that strict discovery missed.
    native_digest=hashlib.sha256(P.data('lab_papers.jsonl.gz',KEY).read_bytes()).hexdigest()
    for n in native:
        if any(r['pi']==n['pi'] and ((r['openalex'] and r['openalex']==n.get('oa')) or
               (r['doi'] and n.get('doi') and ndoi(r['doi'])==ndoi(n['doi']))) for r in discoveries):
            continue
        a=n.get('authorship') or {};r={k:'' for k in discoveries[0]}
        r.update(pi=n['pi'],year=str(n['year']),title=n['title'],doi=ndoi(n.get('doi')),
                 openalex=n.get('oa') or '',dblp=n.get('work') or '',venue=n.get('venue') or '',type=n.get('type') or '',
                 landing=n.get('landing') or '',pdf_urls='[]',identity_status=n.get('identity') or 'native_identity',
                 affiliation_status='stonybrook_authorship',appointment_status='native_appointment_supported',native='True',
                 author_id=a.get('author_id') or '',raw_name=a.get('raw_name') or '',raw_affiliations=json.dumps(a.get('raw_affiliations') or []),
                 byline=json.dumps(n.get('byline') or []),source='Native rebuild from frozen source and reviewed evidence',
                 source_sha256=native_digest,
                 source_evidence=json.dumps([dict(identity=n.get('identity'),appointment=n.get('appointment'),native_work=n.get('oa') or n.get('work'))]))
        discoveries.append(r)
    discoveries.sort(key=lambda r:(r['pi'].lower(),-int(r['year']),r['title']))
    def csv_write(name, rows, fields=None):
        with (OUT/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
    csv_write('papers.csv',discoveries)
    receipt=load_json(OUT/'receipt.json');receipt['pi_paper_records']=len(discoveries)
    receipt['inventory_includes_all_native_associations']=True
    receipt['native_only_inventory_associations']=sum(r['source']=='Native rebuild from frozen source and reviewed evidence' for r in discoveries)
    receipt['distinct_bibliographic_keys']=len({r['doi'] or r['openalex'] or r['dblp'] for r in discoveries})
    receipt['records_with_stonybrook_authorship']=sum(r['affiliation_status']=='stonybrook_authorship' for r in discoveries)
    receipt['records_with_pdf_links']=sum(bool(json.loads(r['pdf_urls'])) for r in discoveries)
    receipt['identity_statuses']=dict(collections.Counter(r['identity_status'] for r in discoveries))
    with (OUT/'lab-summary.csv').open() as f:lab_summary=list(csv.DictReader(f))
    for lab in lab_summary:
        rs=[r for r in discoveries if r['pi']==lab['pi']]
        lab['recovered_records']=len(rs)
        lab['stonybrook_authorship_records']=sum(r['affiliation_status']=='stonybrook_authorship' for r in rs)
        lab['records_with_pdf_links']=sum(bool(json.loads(r['pdf_urls'])) for r in rs)
        lab['identifier_supported_records']=sum(r['identity_status'] not in ['proposed_openalex_identity','name_match_needs_review','unique_dblp_name_needs_review'] for r in rs)
        lab['proposed_identity_records']=len(rs)-lab['identifier_supported_records']
    csv_write('lab-summary.csv',lab_summary)
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    admitted=[dict(pi=n['pi'],year=n['year'],date=n.get('date'),title=n['title'],doi=n.get('doi'),openalex=n.get('oa'),
                   work=n.get('work'),type=n.get('type'),venue=n.get('venue'),landing=n.get('landing'),identity=n.get('identity'),
                   appointment=json.dumps(n.get('appointment')),authorship=json.dumps(n.get('authorship'))) for n in native]
    admitted.sort(key=lambda r:(r['year'],r['pi'].lower(),r['title']))
    csv_write('papers-admitted.csv',admitted)
    distinct={}
    for n in admitted:
        k=n.get('doi') or n.get('openalex') or n.get('work') or (n['title'],n['year'])
        if k not in distinct:distinct[k]={k:v for k,v in n.items() if k not in ['pi','identity','appointment','authorship']};distinct[k]['pis']=[]
        distinct[k]['pis'].append(n['pi'])
    for row in distinct.values():row['pis']='; '.join(sorted(set(row['pis'])))
    csv_write('papers-distinct.csv',list(distinct.values()))
    yearly=[dict(year=y,source_associations=sum(int(r['year'])==y for r in discoveries),
                 native_pi_paper_links=sum(n['year']==y for n in native),
                 distinct_native_works=len({n.get('oa') or n.get('work') for n in native if n['year']==y}),
                 labs_with_papers=len({n['pi'] for n in native if n['year']==y})) for y in range(2016,2027)]
    csv_write('papers-by-year.csv',yearly)
    reviewed={(r['pi'],r['work']):r for r in csv.DictReader((OUT/'all-years-api-review.csv').open())}
    claim_file=P.data('paper-claim-review.json',KEY)
    campus_holds={(d['pi'],d['match'].get('oa')):d['why'] for d in load_json(claim_file).get('decisions',[]) if d['decision']=='hold'} if claim_file.exists() else {}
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
            if (r['pi'],r['openalex']) in campus_holds:
                flags.append('domestic_campus_scope_hold: '+campus_holds[(r['pi'],r['openalex'])])
            if r['author_id'] in p.get('notOpenAlex', []):
                flags.append('rejected_namesake_author_cluster')
            elif r['author_id'] in p.get('mixedOpenAlex', []):
                flags.append('mixed_author_cluster_requires_per_work_identity')
            elif r['author_id'] not in set(p['reviewedOpenAlex'] + p['oaAuthorIds'] + p['dblp']):
                flags.append('identity_not_bound_for_this_source_record')
            if r['affiliation_status'] != 'stonybrook_authorship':
                flags.append('stonybrook_affiliation_not_established_by_bibliography')
            if int(r['year']) not in {x['year'] for x in p.get('listings', [])} and not any(contains(q.get('start') or q.get('facultyStart'),q.get('end') or q.get('facultyEnd'),str(r['year']),asof=q.get('asof') or '2026-12-07')=='supported' for q in p.get('periods', [])):
                flags.append('appointment_year_requires_existing_period_or_listing_proof')
            if len(norm_title(r['title'])) >= 30 and any(by_title.get((r['pi'], norm_title(r['title']), int(r['year']) + offset)) for offset in [-1, 0, 1]):
                flags.append('possible_other_version_of_admitted_paper')
            review=reviewed.get((r['pi'],r['openalex']))
            if review and review.get('reason'):flags.append(review['reason'])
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
                   new_pi_paper_links=len(native)-len(old_rows), original_links_preserved=len(old_keys),
                   labs_with_papers_before=sum(bool(p['counts']['labPapers']) for p in old_pis),
                   labs_with_papers_after=sum(bool(p['counts']['labPapers']) for p in pis),
                   unique_native_works=len({r.get('oa') or r.get('work') for r in native}),
                   matches_frozen_trial=True,discovery_flags=dict(states),native_links_by_year={r['year']:r['native_pi_paper_links'] for r in yearly}, all_students_and_links_preserved=True,
                   code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
                   completed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (OUT / 'integration-result.json').write_text(json.dumps(summary, indent=2)+'\n')
    # Use the existing measurement recipe, evaluating only Stony Brook and
    # retaining every other school's recorded scientific observations unchanged.
    spec = importlib.util.spec_from_file_location('stonybrook_progress_recipe', RECIPE / 'refresh_onboarding.py')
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
    (OUT/'integration-table-row.md').write_text('\n'.join(line for line in (RECIPE/'table.md').read_text().splitlines() if '| Stony Brook |' in line)+'\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()

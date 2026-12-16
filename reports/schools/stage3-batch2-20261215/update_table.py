"""Build a guarded, scoped progress update from native verification evidence.

Run with PYTHONPATH pointing to this checkout's tools. This only writes a preview;
--apply copies the verified preview into the shared report if its preimages match.
"""
import argparse
import copy
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import atlas_paths as P
import paper_code as PC


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_text())


def encode(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2) + '\n').encode()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--evidence', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    evidence = read(args.evidence)
    updates = evidence['schools']
    expected = set(evidence['five_school_batch'] + evidence['previous_closeouts'])
    assert len(expected) == 14 and set(updates) == expected
    for key, result in updates.items():
        assert result['gates']['3']['gate'] == 'pass' and result['gates']['3']['open'] == 0
        assert result['inputs_unchanged_during_read']
        for name, sha in result['input_sha256'].items():
            path = Path(result['input_paths'][name])
            assert (digest(path.read_bytes()) if path.is_file() else None) == sha, (key, name, 'changed input')
    source = Path(P.CODE) / 'reports/schools/easy-wins-20261126'
    names = ['snapshot.json', 'onboarding-snapshot.json', 'snapshot-ranked.json', 'table.md', 'table.csv', 'table.txt', 'validation.json', 'README.md', 'render.py']
    preimages = {name: (source / name).read_bytes() for name in names}
    preview = args.out
    preview.mkdir(parents=True, exist_ok=True)
    for name, raw in preimages.items():
        (preview / name).write_bytes(raw)
    for name in ['website-publication.json', 'first100-cohort.json']:
        if (source / name).is_file():
            shutil.copy2(source / name, preview / name)
    snapshot = read(preview / 'snapshot.json')
    onboarding = read(preview / 'onboarding-snapshot.json')
    ranked_before = read(preview / 'snapshot-ranked.json')
    before_rows = {r['school']: r for r in ranked_before['rows']}
    code_before = {k: copy.deepcopy(r.get('paper_code')) for k, r in before_rows.items()}
    assert len(before_rows) == 105
    retained_copies = {}
    for row in snapshot['rows'] + onboarding['rows']:
        key = row['school']
        if key not in updates:
            continue
        result = updates[key]
        measured = copy.deepcopy(result['native'])
        assert measured['status'] == 'measured'
        old_native = row.get('native', row)
        old = copy.deepcopy(old_native)
        measured['copies'] = copy.deepcopy(old.get('copies'))
        measured['copy_recount_path'] = old.get('copy_recount_path')
        same_inventory = (old.get('source_sha256', {}).get('lab_papers.jsonl.gz') == measured['source_sha256']['lab_papers.jsonl.gz'])
        measured['copy_inventory_status'] = old.get('copy_inventory_status', 'current') if same_inventory else 'stale'
        measured['copy_observation_retained'] = dict(previous_measured_at_utc=old.get('copy_observation_retained', {}).get('previous_measured_at_utc', old.get('measured_at_utc')), inventory_unchanged=same_inventory,
                                                  note='No copy recount in this Stage3 refresh; the previous dated copy observation is retained.')
        retained_copies[key] = measured['copy_observation_retained']
        if 'native' in row:
            row['native'].update(measured)
        else:
            row.update(measured)
        row.update(gates=copy.deepcopy(result['gates']), checked_at_utc=result['checked_at_utc'], code_commit=result['code_commit'])
        if 'source_sha256' in row:
            row['source_sha256'].update(measured['source_sha256'])
        if 'roster_coverage' in row and 'roster_years_open' in result['gates']['1']:
            row['roster_coverage'] = {k: copy.deepcopy(v) for k, v in result['gates']['1'].items() if k.startswith('roster_')}
    stamp = max(r['checked_at_utc'] for r in updates.values())
    snapshot['partial_native_refresh'] = dict(schools=sorted(updates), at_utc=stamp, code_commit=next(iter(updates.values()))['code_commit'], retain_stage11_observations=True,
        note='Five source-ready Stage3 closeouts verified plus nine recent completions reconciled. Other91 school measurements retain their individual values and dates.',
        downstream_note='Stages0–9 and PI/student/paper counts rechecked only for these14 schools. Copy observations retain their original dates and are marked stale when their paper inventory changed. Stage11 observations and existing Stage12 disclosure content are preserved.')
    snapshot['refresh_scope'] = dict(remeasured_schools=sorted(updates), note=snapshot['partial_native_refresh']['note'])
    snapshot['stage3_batch2_refresh'] = dict(at_utc=stamp, five_school_batch=evidence['five_school_batch'], previous_closeouts=evidence['previous_closeouts'], evidence='native-verification.json')
    onboarding['latest_partial_refresh'] = dict(schools=sorted(expected & {r['school'] for r in onboarding['rows']}), observed_at_utc=stamp, source='Stage3 batch2 native verification')
    (preview / 'snapshot.json').write_bytes(encode(snapshot))
    (preview / 'onboarding-snapshot.json').write_bytes(encode(onboarding))
    subprocess.run([sys.executable, str(source / 'render.py')], env=dict(os.environ, ATLAS_PROGRESS_OUT_DIR=str(preview)), check=True)
    after = read(preview / 'snapshot-ranked.json')
    after_rows = {r['school']: r for r in after['rows']}
    # Some historical snapshots duplicate older code counts in onboarding.
    # Keep each displayed row's existing observation as the authority.
    for key, row in after_rows.items():
        row['paper_code'] = copy.deepcopy(code_before[key])
    (preview / 'snapshot-ranked.json').write_bytes(encode(after))
    with (preview / 'table.csv').open(newline='') as stream:
        table = list(csv.DictReader(stream))
    by_label = {r['label']: r for r in after_rows.values()}
    for cells in table:
        cells.update(PC.cells(code_before[by_label[cells['School']]['school']]))
    with (preview / 'table.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)
    lines = ['| ' + ' | '.join(table[0]) + ' |', '| ' + ' | '.join(['---'] * len(table[0])) + ' |']
    lines += ['| ' + ' | '.join(str(value) for value in row.values()) + ' |' for row in table]
    (preview / 'table.txt').write_text('\n'.join(lines) + '\n')
    rendered_md = (preview / 'table.md').read_text()
    begin = rendered_md.index('| # | School |')
    end = rendered_md.index('\n\n', begin)
    (preview / 'table.md').write_text(rendered_md[:begin] + '\n'.join(lines) + rendered_md[end:])
    assert set(after_rows) == set(before_rows)
    for key, row in after_rows.items():
        assert row.get('paper_code') == code_before[key], (key, 'Stage11 changed')
        if key not in updates:
            previous = copy.deepcopy(before_rows[key]); current = copy.deepcopy(row)
            previous.pop('rank', None); current.pop('rank', None)
            assert previous == current, (key, 'unrelated school changed', sorted(k for k in set(previous) | set(current) if previous.get(k) != current.get(k)))
        else:
            assert row['gates']['3']['gate'] == 'pass'
            assert row['stage3_done'] == row['stage3_total']
    passed = sum(r['gates']['3']['gate'] == 'pass' for r in after_rows.values())
    batch_total = sum(updates[k]['stage3_inventory']['total'] for k in evidence['five_school_batch'])
    assert passed == 36, passed
    summary = (f'**Stage3: {passed}/105 schools complete; {105-passed} remain.** Native verification: {stamp}. '
               f'This batch verifies Cornell, WashU, Cambridge, Penn and Oxford ({batch_total:,} PIs in the Stage3 process inventory) using their existing source repairs. '
               'It also incorporates the nine recent closeouts missing from the table. [Verification and scope](../stage3-batch2-20261215/REPORT.md).')
    original_md = preimages['table.md'].decode()
    for paragraph in original_md.split('\n\n'):
        if paragraph.startswith('**Stage3:') and 'stage3-batch2-20261215/REPORT.md' in paragraph:
            original_md = original_md.replace(paragraph + '\n\n', '', 1)
            break
    table_start = original_md.index('| # | School |')
    table_end = original_md.index('\n\n', table_start)
    rendered = (preview / 'table.md').read_text()
    new_start = rendered.index('| # | School |')
    new_end = rendered.index('\n\n', new_start)
    merged_md = original_md[:table_start] + rendered[new_start:new_end] + original_md[table_end:]
    merged_md = merged_md.replace('# All-school progress refresh\n', '# All-school progress refresh\n\n' + summary + '\n', 1)
    # Earlier scoped notes remain historical; date labels prevent stale headline totals.
    merged_md = merged_md.replace('Latest partial native update: Brown and MBZUAI,', 'Previous partial native update: Brown and MBZUAI,', 1)
    merged_md = merged_md.replace('**Recorded Stage2: 95/105; Stage3: 22/105.**', '**At that checkpoint: Stage2 95/105; Stage3 22/105.**')
    stage12_before = original_md[original_md.index('## Stage 12'):table_start]
    assert merged_md[merged_md.index('## Stage 12'):merged_md.index('| # | School |')] == stage12_before
    (preview / 'table.md').write_text(merged_md)
    readme = preimages['README.md'].decode()
    for paragraph in readme.split('\n\n'):
        if paragraph.startswith('**Stage3:') and 'stage3-batch2-20261215/REPORT.md' in paragraph:
            readme = readme.replace(paragraph + '\n\n', '', 1)
            break
    readme = readme.replace('\n\n', '\n\n' + summary + '\n\n', 1)
    (preview / 'README.md').write_text(readme)
    validation = read(preview / 'validation.json')
    validation['stage3_batch2'] = dict(schools_refreshed=sorted(updates), five_school_batch=evidence['five_school_batch'],
        stage3_pass=passed, tracked_schools=105, unrelated_school_rows_preserved=91, stage11_all105_preserved=True,
        stage12_bytes_preserved=True, source_data_modified=False, copies=retained_copies)
    (preview / 'validation.json').write_bytes(encode(validation))
    outputs = [n for n in names if n != 'render.py']
    receipt = dict(before_sha256={n:digest(preimages[n]) for n in names}, after_sha256={n:digest((preview/n).read_bytes()) for n in outputs},
        stage3_pass=passed, stage3_remaining=105-passed, five_school_pis=batch_total, refreshed_schools=sorted(updates),
        protected_schools=91, stage11_preserved=True, stage12_preserved=True, rendered_with=digest(preimages['render.py']))
    (preview / 'scoped-update-receipt.json').write_bytes(encode(receipt))
    if args.apply:
        # Reject concurrent edits before replacing any shared report file.
        assert all((source/n).read_bytes() == raw for n, raw in preimages.items()), 'Shared report changed; rebuild the preview before applying.'
        for n in outputs:
            (source/n).write_bytes((preview/n).read_bytes())
    print(json.dumps(dict(stage3_pass=passed, stage3_remaining=105-passed, five_school_pis=batch_total, applied=args.apply, receipt=str(preview/'scoped-update-receipt.json'))))


if __name__ == '__main__':
    main()

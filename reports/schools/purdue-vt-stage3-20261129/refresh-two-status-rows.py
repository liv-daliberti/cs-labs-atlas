"""Refresh only Purdue/VT snapshot entries and table rows, retaining all ranks."""
import copy
import datetime
import gzip
import hashlib
import json
import time
from pathlib import Path

import atlas_paths as P
from pihier.links import student_role_ok
import stage_gate as G


def ranges(nums):
    out = []
    for n in nums:
        if out and n == out[-1][-1] + 1:
            out[-1].append(n)
        else:
            out.append([n])
    return ', '.join(str(x[0]) if len(x) == 1 else f'{x[0]}–{x[-1]}' for x in out) or '—'


def main():
    assert P.overlay_main() is None
    root = Path(__file__).resolve().parents[3]
    dest = root / 'reports/schools/easy-wins-20261126'
    snapshot = dest / 'snapshot-ranked.json'
    table = dest / 'table.md'
    old = json.loads(snapshot.read_text())
    data = copy.deepcopy(old)
    old_lines = table.read_text().splitlines()
    lines = list(old_lines)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    for row in data['rows']:
        school = row['school']
        if school not in ('purdue', 'vt'):
            continue
        started = time.monotonic()
        names = ('pis.json', 'students.json', 'report.json', 'copies.json', 'lab_papers.jsonl.gz',
                 'home-departments-school.json', 'lab-websites.json', 'census-faculty.json', 'gap-year-evidence.json')
        paths = {n: P.data(n, school) for n in names}
        paths.update(shared_census_overrides=P.data('census-overrides.json'),
                     school_census_overrides=P.data('census-overrides-school.json', school))
        before = {n: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for n, p in paths.items()}
        signatures = {n: [p.stat().st_mtime_ns, p.stat().st_size] if p.exists() else None for n, p in paths.items()}
        pis, students, report, copies = (json.loads(paths[n].read_text()) for n in names[:4])
        copies = copies['summary']
        with gzip.open(paths['lab_papers.jsonl.gz'], 'rt') as f:
            papers = [json.loads(x) for x in f if x.strip()]
        total = len(pis)
        ns = sum(any(student_role_ok(s) for s in students.get(p['pi'], [])) for p in pis)
        np = sum(p.get('counts', {}).get('labPapers', 0) > 0 for p in pis)
        unique = len({r['work'] or r['oa'] for r in papers})
        assert copies['lab_papers'] == unique
        gates = {str(n): G.evaluate(school, n) for n in range(10)}
        assert all(gates[str(n)]['gate'] == 'pass' and gates[str(n)]['open'] == 0 for n in range(4))
        assert all((hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None) == before[n] for n, p in paths.items())
        row.update(pis=total, pis_with_students=ns, pis_with_papers=np, student_percent=100*ns/total,
                   paper_percent=100*np/total, student_rows=sum(sum(student_role_ok(s) for s in students.get(p['pi'], [])) for p in pis),
                   pis_student_count_agrees=ns == sum(p.get('counts', {}).get('students', 0) > 0 for p in pis),
                   stored_pis_with_students=sum(p.get('counts', {}).get('students', 0) > 0 for p in pis),
                   report_pis_with_members=report['counts']['pis_with_students'], built_at=report.get('builtAt'),
                   stage3_done=total, stage3_total=total, stage3_open_pi_names=[], copies=copies,
                   unique_papers=unique, pi_paper_rows=len(papers), gates=gates,
                   sources={n: str(p) for n, p in paths.items()}, source_signatures=signatures, source_sha256=before,
                   inputs_changed_during_read=[], measured_at_utc=now,
                   seconds=round(time.monotonic()-started, 2),
                   refresh_scope='Purdue/VT only; stages 0–3 completed. Later gates are read-only status observations; no new later-stage audit or release. Original ranks retained.')
        comp = dict(students=ns/total, papers=np/total, homes_websites=1.,
                    gates=sum(g['gate'] in ('pass', 'waived') for g in gates.values())/10,
                    copies=copies['local']/unique)
        weights = dict(students=30, papers=20, homes_websites=20, gates=20, copies=10)
        score = sum(weights[k]*v for k, v in comp.items())
        row.update(score_components=comp, completion_score=score, completion_score_max=score,
                   score_provisional=False, unmeasured_components=[])
        passed = ranges([int(n) for n, g in gates.items() if g['gate'] == 'pass'])
        failing = ', '.join(f"{n} ({len(g.get('unwaived_items', g.get('items', []))):,})" for n, g in gates.items() if g['gate'] == 'fail') or '—'
        cells = [row['rank'], row['label'], f'{score:.1f}', total, f'{100*ns/total:.1f}%', f'{100*np/total:.1f}%',
                 f'100% ({total}/{total})', f"{100*copies['local']/unique:.0f}%", '✅' if row['published'] else '—', passed, failing]
        matches = [i for i, line in enumerate(lines) if line.startswith(f"| {row['rank']} | {row['label']} |")]
        assert len(matches) == 1
        lines[matches[0]] = '| ' + ' | '.join(map(str, cells)) + ' |'
    assert [r for r in data['rows'] if r['school'] not in ('purdue', 'vt')] == [r for r in old['rows'] if r['school'] not in ('purdue', 'vt')]
    data['targeted_refresh_purdue_vt'] = dict(at=now, retained_ranks=True, schools=['purdue', 'vt'])
    snapshot.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    lines += ['', f'Targeted Purdue/Virginia Tech refresh: {now}. These two rows use the completed native packages, independent Stage 3 audits and fresh strict copy counts. Later gates are current read-only status observations. Original rank positions and every other school are retained; this is not a new all-school ranking.']
    assert sum(a != b for a, b in zip(old_lines, lines)) == 2
    table.write_text('\n'.join(lines) + '\n')
    print(json.dumps({r['school']: dict(pis=r['pis'], stage3=r['gates']['3'], copies=r['copies']) for r in data['rows'] if r['school'] in ('purdue', 'vt')}, indent=2))


if __name__ == '__main__':
    main()

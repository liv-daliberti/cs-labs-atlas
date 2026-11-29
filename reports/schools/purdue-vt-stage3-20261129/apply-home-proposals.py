"""Apply the independently prepared final unit-normalization batch after re-reading original sources."""
import importlib.util
import json
from pathlib import Path

import atlas_paths as P

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source_repairs', HERE / 'apply-site-repairs.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def main():
    school = 'purdue'
    target = P.reviewed_path('census-overrides-school.json', school, code=Path.cwd())
    doc = json.loads(target.read_text())
    receipts = []
    for name in ('remaining-cit-roster-home-proposals.json', 'remaining-generic-home-proposals.json'):
        proposals = json.loads((HERE / 'purdue-review' / name).read_text())['rows']
        for fix in proposals:
            evidence = [fix['evidence']]
            if fix.get('secondary_source'):
                evidence.append(fix['secondary_source']['evidence'])
            if fix.get('administrative_observation'):
                evidence.append(fix['administrative_observation']['evidence'])
            for item in evidence:
                page = R.source(school, item['sha256'])
                assert ' '.join(item['quote'].split()) in page['text'], (fix['name'], item)
            row = doc.setdefault(fix['name'], {})
            old_evidence = list(row.get('home_department_evidence', []))
            row.update(home_department=fix['suggested_home'], home_department_evidence=evidence,
                       why_home_department=fix['why'], primary_stated=False,
                       home_reviewed_by='codex-purdue-vt-stage3-1129', home_reviewed_on='2026-11-29')
            if old_evidence:
                row.setdefault('prior_home_department_evidence', old_evidence)
            row['also_home_departments'] = list(dict.fromkeys(fix.get('also', []) +
                [u for u in row.get('also_home_departments', [])
                 if u not in (fix['current_home'], fix['suggested_home'])]))
            if fix['suggested_home'] == 'Libraries and School of Information Studies':
                # Both labels normalize to the same academic unit; no appointment is superseded.
                row.pop('superseded_home_department', None)
                row.pop('why_superseded_home_department', None)
            elif fix.get('primary_unresolved'):
                row['primary_unresolved'] = fix['primary_unresolved']
                row['also_home_departments'] = list(dict.fromkeys(row['also_home_departments'] +
                    [u for u in fix['primary_unresolved'] if u != fix['suggested_home']]))
                row.pop('superseded_home_department', None)
                row.pop('why_superseded_home_department', None)
            else:
                row.pop('primary_unresolved', None)
                row['superseded_home_department'] = fix['superseded_home_department']
                row['why_superseded_home_department'] = fix['superseded_home_department_reason']
            row.pop('superseded_home_department_reason', None)
            if fix.get('administrative_note'):
                row['administrative_home_observation'] = fix['administrative_note']
            receipts.append(dict(name=fix['name'], home=fix['suggested_home'], source_sha256=[e['sha256'] for e in evidence]))
    target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(receipts))


if __name__ == '__main__':
    main()

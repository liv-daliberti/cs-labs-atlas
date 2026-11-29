"""Apply the complete independently prepared affiliation cleanup after original-source checks."""
import argparse
import importlib.util
import json
from pathlib import Path

import atlas_paths as P

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source_repairs', HERE / 'apply-site-repairs.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['purdue', 'vt'])
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    assert report['school'] == args.school
    target = P.reviewed_path('census-overrides-school.json', args.school, code=Path.cwd())
    doc = json.loads(target.read_text())
    for case in report['cases']:
        fix = case['root_apply']
        proof = list(fix['home_department_evidence'])
        proof += [e for removal in fix.get('superseded_also_home_departments', []) for e in removal['evidence']]
        proof += [e for e in case.get('evidence', []) if e.get('url') and e.get('sha256') and e.get('quote')]
        for item in proof:
            page = R.source(args.school, item['sha256'])
            assert ' '.join(item['quote'].split()) in page['text'], (case['pi'], item['quote'])
        assert all(k.startswith(('home_', 'also_home_', 'why_home_', 'superseded_', 'why_superseded_'))
                   or k in ('primary_stated', 'primary_unresolved') for k in fix), (case['pi'], list(fix))
        row = doc.setdefault(case['pi'], {})
        row.setdefault('before_whole_population_affiliation_cleanup',
                       {k: row[k] for k in row if k.startswith(('home_', 'also_home_', 'why_home_'))
                        or k in ('primary_stated', 'primary_unresolved')})
        row.update(fix)
        if fix.get('primary_stated'):
            row.pop('primary_unresolved', None)
            row.pop('home_selection_basis', None)
        for key in ('primary_unresolved', 'home_selection_basis'):
            if key in fix and not fix[key]:
                row.pop(key, None)
        row.update(home_reviewed_by='codex-purdue-vt-stage3-1129', home_reviewed_on='2026-11-29')
        if case.get('roles'):
            row['home_secondary_role_observations'] = case['roles']
    target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    print(args.school, 'source-verified affiliation corrections', len(report['cases']))


if __name__ == '__main__':
    main()

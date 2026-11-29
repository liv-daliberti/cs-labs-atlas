"""Revalidate independent source proposals, then prepare the VT decision batch."""
import importlib.util
import json
from pathlib import Path

import atlas_paths as P

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source_repairs', HERE / 'apply-site-repairs.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def main():
    proposals = json.loads((HERE / 'vt-review/completed-fetch-proposals.json').read_text())
    fixes = dict(sites=[], bounded_outcomes=[])
    target = P.reviewed_path('census-overrides-school.json', 'vt', code=Path.cwd())
    homes = json.loads(target.read_text())
    for case in proposals['cases']:
        src = case['source']
        page = R.source('vt', src['sha256'])
        quotes = case['literal_quotes']
        for quote in quotes:
            assert ' '.join(quote.split()) in page['text'], (case['pi'], quote)
        action = case['proposed_action']
        if action == 'follow_literal_named_lab':
            continue
        why = case['explanation'] or 'Original captured owned page names the PI and the Virginia Tech academic role.'
        if action == 'pi_left_school_site_moved' or action == 'bounded_profile_only_outcome':
            code = 'pi_left_school_site_moved' if action == 'pi_left_school_site_moved' else 'profile_only_no_homepage'
            fixes['bounded_outcomes'].append(dict(pi=case['pi'], reason_code=code,
                sources=[dict(url=src['url'], sha256=src['sha256'], quote=q) for q in quotes],
                why=why + ' Source findings: ' + ' | '.join(quotes) +
                    ' This records only the examined sources; it makes no global website-absence or archive-availability claim.'))
        else:
            fixes['sites'].append(dict(pi=case['pi'], url=src['url'], sha256=src['sha256'],
                name_quote=quotes[0], tie_quote=quotes[-1], why=why,
                kind='lab_site' if action == 'accept_named_vt_lab' else 'pi_homepage'))
        followup = case.get('home_followup')
        if followup:
            row = homes[case['pi']]
            row.setdefault('prior_home_department_evidence', row['home_department_evidence'])
            row['home_department_evidence'] = [dict(url=src['url'], sha256=src['sha256'],
                quote=quotes[0], kind='faculty_owned_site', ordered_departments=followup['ordered_departments'])]
            row.update(primary_stated=False, home_selection_basis='first_listed_site',
                       why_home_department=followup['note'], home_reviewed_on='2026-11-29',
                       home_reviewed_by='codex-purdue-vt-stage3-1129')
            row.pop('primary_unresolved', None)
            units = followup['ordered_departments'][1:]
            if followup.get('other_affiliation'):
                units.append(followup['other_affiliation'])
            row['also_home_departments'] = list(dict.fromkeys(row.get('also_home_departments', []) + units))
    target.write_text(json.dumps(homes, indent=1, ensure_ascii=False) + '\n')
    output = HERE / 'vt-fetched-repair-spec.json'
    output.write_text(json.dumps(fixes, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: len(v) for k, v in fixes.items()}))


if __name__ == '__main__':
    main()

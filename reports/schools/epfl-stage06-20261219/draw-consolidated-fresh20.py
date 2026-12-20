"""Draw one reproducible unjudged check: twenty cases, or every smaller case."""
import argparse
import datetime
import hashlib
import json
import random
from pathlib import Path

import atlas_paths as P


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--proposal', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    proposal_path, output = Path(args.proposal), Path(args.output)
    assert output.resolve().is_relative_to(P.SCRATCH.resolve())
    proposal = json.loads(proposal_path.read_text())
    assert proposal['school'] == 'epfl' and proposal['scientific_inputs_changed'] is False
    admissions = bool(proposal['new_membership_cases'])
    kind = 'new_membership_cases' if admissions else 'correction_and_identity_cases'
    cases = sorted(proposal['new_membership_cases'] if admissions else proposal['correction_cases'] + proposal['identity_cases'], key=lambda c: c['case_id'])
    assert cases and len({c['case_id'] for c in cases}) == len(cases)
    population = ([dict(case_id=c['case_id'], pi=c['pi'], name=c['name'], expected_new_student_id=c['expected_new_student_id'], memberships=c['memberships']) for c in cases]
                  if admissions else [dict(case_id=c['case_id'], name=c.get('name'),
                                            decision={k: v for k, v in (c.get('correction') or c['identity_decision']).items()
                                                      if k not in {'reason', 'reviewed_by', 'reviewed_on', 'proposal_sha256', 'independent_review_sha256'}}) for c in cases])
    size = min(20, len(population))
    population_sha = digest(population)
    seed = int(population_sha[:16], 16)
    selected = random.Random(seed).sample(population, size)
    binding = dict(file=proposal_path.name, path=str(proposal_path), sha256=sha(proposal_path))
    if output.exists():
        old = json.loads(output.read_text())
        assert old['proposal'] == binding and old['population_sha256'] == population_sha
        assert old['sample_case_ids'] == [c['case_id'] for c in selected]
        print(json.dumps(dict(status='preserved_original_draw', path=str(output), sha256=sha(output))))
        return
    payload = dict(school='epfl', drawn_by='codex-epfl-stage06-20261219', drawn_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), status='unjudged_requires_fresh_independent_original_source_review', proposal=binding, population_size=len(population), population_sha256=population_sha, seed=seed, seed_policy='first16hex_of_complete_sorted_scientific_case_population_sha256', sample_size=size, sample_population=kind, sample_case_ids=[c['case_id'] for c in selected], sample=selected, protocol_bars=dict(membership_errors_max=1, role_year_errors_max=2, doubtful_weight=0.5), qualification='No verdicts or signoff copied. This draw does not approve any scientific mutation. Same exact population/proposal reopens this preserved draw; genuine repaired populations require separate preserved proposals and fresh independent checks.')
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(status='new_unjudged_draw', population_size=len(population), population_sha256=population_sha, seed=seed, path=str(output), sha256=sha(output))))


if __name__ == '__main__':
    main()

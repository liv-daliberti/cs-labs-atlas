"""Propose additive finite-year operations from hash-bound independent reviews."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(args):
    assert not args.out.exists(), 'Keep every previous operation proposal'
    source = Path(__file__).resolve().parents[3]
    target = P.reviewed_path('census-overrides-school.json', 'whu', code=source)
    baseline = json.loads(target.read_text())
    population = json.loads(Path(__file__).with_name('population.json').read_text())
    assert len(population['people']) == 109
    needed = {}
    for name in population['people']:
        proven = {int(year) for evidence in baseline[name].get('gap_year_evidence', [])
                  for year in evidence.get('proves_years', [])}
        missing = set(baseline[name]['unproven_years']) - proven
        if missing:
            needed[name] = missing
    after = copy.deepcopy(baseline)
    reviews, sources, pending = [], [], []
    for path in args.review:
        receipt = json.loads(path.read_text())
        assert receipt['school'] == 'whu' and receipt['verdict'] == 'pass'
        proposal = Path(receipt['proposal']['path'])
        assert digest(proposal) == receipt['proposal']['sha256']
        packet = json.loads(proposal.read_text())
        assert packet['school'] == 'whu'
        reviews.append(dict(path=str(path.resolve()), sha256=digest(path), proposal=receipt['proposal']))
        reviewer = receipt['reviewer']
        if 'cases' in packet:
            for case in packet['cases']:
                evidence = {k: case[k] for k in ['url', 'sha256', 'quote', 'observed', 'kind', 'source_file']}
                evidence['subject_title'] = case['ownership_quote']
                evidence['proves_years'] = case['proves_years']
                pending.append((case['person'], evidence, reviewer))
        else:
            assert packet['baseline_reviewed']['sha256'] == digest(target)
            approved = receipt.get('documents', [receipt['document']] if 'document' in receipt else [])
            allowed_sha = {doc['sha256'] for doc in approved}
            finite_facts = {(fact['person'], fact['year'], fact['source_sha256'])
                            for fact in receipt.get('approved_new_finite_years', [])}
            allowed_sha.update(sha for _, _, sha in finite_facts)
            assert allowed_sha, 'A roster receipt must explicitly name its reviewed originals'
            for doc in packet['source_documents']:
                if doc.get('usable') and doc['sha256'] in allowed_sha:
                    sources.append({k: doc[k] for k in ['url', 'sha256', 'timestamp', 'final_url', 'response_headers']})
            for name, person in packet['proposals'].items():
                for evidence in person['evidence']:
                    if evidence['sha256'] in allowed_sha:
                        candidate = copy.deepcopy(evidence)
                        if finite_facts:
                            candidate['proves_years'] = [year for year in candidate['proves_years']
                                                        if (name, year, candidate['sha256']) in finite_facts]
                        if candidate['proves_years']:
                            pending.append((name, candidate, reviewer))
    covered = {name: set() for name in needed}
    for name, original, reviewer in pending:
        assert name in needed
        years = set(original['proves_years']) & needed[name] - covered[name]
        if not years:
            continue
        raw = Path(original['source_file'])
        assert digest(raw) == original['sha256']
        evidence = copy.deepcopy(original)
        evidence.update(proves_years=sorted(years), reviewed_by=reviewer, reviewed_on='2026-12-11')
        after[name].setdefault('gap_year_evidence', []).append(evidence)
        for year in years:
            after[name].setdefault('gap_ladder', {})[str(year)] = (
                'Exact retained original independently read on 2026-12-11 proves this historical appointment year under D-0149. '
                'Original unproven_years/why_unproven remain as listing-search history; no interval or bibliography grant is added.')
        covered[name].update(years)
    operations = []
    for name, before in baseline.items():
        if before == after[name]:
            continue
        assert {k: v for k, v in after[name].items() if k not in ('gap_year_evidence', 'gap_ladder')} == {
            k: v for k, v in before.items() if k not in ('gap_year_evidence', 'gap_ladder')}
        for key in ('gap_year_evidence', 'gap_ladder'):
            if key in before:
                if isinstance(before[key], list):
                    assert after[name][key][:len(before[key])] == before[key]
                else:
                    assert all(after[name][key][k] == v for k, v in before[key].items())
        operations.append(dict(person=name, before=before, after=after[name]))
    remaining = {name: sorted(years - covered[name]) for name, years in needed.items() if years - covered[name]}
    result = dict(school='whu', source_reviews=reviews, source_date_bindings=sources,
                  target=str(target), target_before_sha256=digest(target), operations=operations,
                  changed_people=len(operations), baseline_people=len(needed), baseline_pi_years=sum(map(len, needed.values())),
                  proposed_new_pi_years=sum(map(len, covered.values())), proposed_fully_closed_people=len(needed)-len(remaining),
                  remaining_unproven=remaining, independent_operation_review='pending', canonical_writes=False,
                  limitations='Roster proofs accept only literal professor/associate-professor rows in the actual archived year; lecturer rows grant nothing. Career proofs cover only explicitly reviewed missing years. No interval or bibliography grant.')
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['changed_people', 'proposed_new_pi_years', 'proposed_fully_closed_people']}))
    print('PROPOSAL_SHA256', digest(args.out))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, action='append', required=True,
                        help='Source review receipts, in proof preference order (career sources first)')
    parser.add_argument('--out', type=Path, required=True)
    main(parser.parse_args())

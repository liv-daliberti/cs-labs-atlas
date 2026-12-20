"""Translate the nine signed v2 source exceptions into exact prepared edits."""
import copy
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path.cwd() / 'reports/schools/epfl-stage06-20261219'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    source_path = REPORT / 'independent-temporal-v2-exception-facts.json'
    source_bytes = source_path.read_bytes()
    assert hashlib.sha256(source_bytes).hexdigest() == '7453f4bdb5d261835eb8eeea7fdaf3ede33e69b743ba79e3cb67f548c8eeaae5'
    source = json.loads(source_bytes)
    proposal_path = REPORT / 'proposed-legacy-temporal-repairs.v2.json'
    assert hashlib.sha256(proposal_path.read_bytes()).hexdigest() == source['proposal_sha256']
    proposal = json.loads(proposal_path.read_text()); cases = {c['case_id']: c for c in proposal['cases']}
    helpers = runpy.run_path(str(BASE / 'recall_evidence.py'))
    edits = []; annotations = []
    for finding in source['cases']:
        case = cases[finding['case_id']]
        before = case['correction']['relations'][finding['prepared_relation_index']]
        assert before == finding['before_relation'] and digest(before) == finding['prepared_relation_sha256']
        operation = finding['operation']
        if operation == 'flag_prepared_period':
            assert before['role'] == 'member' and not before.get('student_period_unproven')
            replacement = copy.deepcopy(finding['replacement_relation'])
            assert replacement == dict(before, student_period_unproven=True)
        elif operation == 'remove_prepared_membership':
            assert before['type'] == 'researched_membership'
            replacement = None
        else:
            assert operation == 'replace_prepared_relation'
            replacement = copy.deepcopy(finding['replacement_relation'])
            assert replacement['role'] == 'phd' and replacement['years'] in [[2017], [2025]]
            assert replacement.get('degree_conferral_not_asserted') and replacement.get('programme_span_not_asserted')
        evidence = copy.deepcopy(replacement['sources']if operation=='replace_prepared_relation'else before['sources'])
        if replacement:
            evidence.extend(s for s in replacement['sources'] if s not in evidence)
        observation = finding.get('source_observation')
        if observation:
            proof = {k: observation[k] for k in ['url', 'sha256', 'quote']}
            if proof not in evidence:
                evidence.append(proof)
        for proof in evidence:
            path = BASE / 'legacy-source-bytes' / proof['sha256']
            if not path.exists():
                capture = helpers['original'](proof['url'], proof['sha256']); assert capture is not None, proof
                path.write_bytes(capture['raw'])
            raw = path.read_bytes(); assert hashlib.sha256(raw).hexdigest() == proof['sha256']
            text = raw.decode('utf-8', 'replace')
            assert proof['quote'] in text or R.norm_text(proof['quote']) in R.page_text(raw), (finding['case_id'], proof)
        edits.append(dict(pi=finding['pi'], student=finding['student'], relation_sha256=digest(before), replacement=replacement))
        if operation=='replace_prepared_relation':
            finding['finding']+=' The earlier condensed API excerpt remains in frozen before provenance only; this replacement cites verbatim original JSON metadata blocks.'
        held=finding.get('held_claim','')
        held_text=held.get('reason','')if isinstance(held,dict)else held
        annotations.append(dict(pi=finding['pi'], student=finding['student'], reason_append=finding['finding'] + ' ' + held_text,
                                evidence=evidence, held_source_events=[dict(kind=operation, previous_years=before['years'],
                                                                           source_sha256=before['sources'][0]['sha256'],held_claim=held)]))
    assert len(edits) == 9
    out = BASE / 'v2-exception-edit-supplement.json'
    out.write_text(json.dumps(dict(status='proposed_exact_v3_postimages_still_require_independent_review', facts=[], holds=[], replace_pages=[],
                                   annotations=annotations, edit_prepared_relations=edits,
                                   signed_source_facts_sha256=hashlib.sha256(source_bytes).hexdigest()), indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), exact_prepared_edits=len(edits))))


if __name__ == '__main__':
    main()

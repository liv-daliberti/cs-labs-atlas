"""Translate independent source findings into exact retained-relation selectors."""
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
    old_path = REPORT / 'proposed-legacy-temporal-repairs.json'
    old = json.loads(old_path.read_text())
    source_path = REPORT / 'independent-temporal-cohort-source-facts.json'
    source_bytes = source_path.read_bytes(); source = json.loads(source_bytes)
    assert source['rejected_temporal_proposal_sha256'] == hashlib.sha256(old_path.read_bytes()).hexdigest()
    by_case = {c['case_id']: c for c in old['cases']}
    helpers = runpy.run_path(str(BASE / 'recall_evidence.py'))
    facts = []; removals = []; annotations = []; prepared_flags = []
    for finding in source['cases']:
        case = by_case[finding['case_id']]; pi, sid = finding['pi'], finding['student']
        assert case['case_id'] == f'{pi}|{sid}'
        prepared = finding.get('phase') == 'prepared'
        index = finding.get('unsupported_retained_relation_index')
        if prepared:
            assert finding['operation'] == 'flag_prepared_period'
            relation = case['correction']['relations'][finding['prepared_relation_index']]
            assert relation == finding['before_relation']
            assert digest(relation) == finding['prepared_relation_sha256']
            assert relation['role'] == 'member' and not relation.get('student_period_unproven')
            expected = dict(relation, student_period_unproven=True, programme_span_not_asserted=True)
            assert finding['supported_episodes'] == [expected]
            prepared_flags.append(dict(pi=pi, student=sid, relation_sha256=digest(relation)))
        elif index is not None:
            relation = case['correction']['relations'][index]
            assert relation['role'] == finding['before_role'] and relation['years'] == finding['before_years']
            assert finding['source']['sha256'] in {s['sha256'] for s in relation['sources']}
            removals.append(dict(pi=pi, student=sid, relation_sha256=digest(relation)))
        else:
            assert finding.get('phase') == 'add_only'
            assert finding['operation'] == 'preserve_source_supported_group_observations'
        evidence = [finding['source']] if finding.get('source') else []
        for episode in finding['supported_episodes']:
            if prepared:
                evidence.extend(episode['sources'])
                continue
            proof = {k: episode[k] for k in ['url', 'sha256', 'quote']}
            evidence.append(proof)
            facts.append(dict(pi=pi, student=sid,
                              relation=dict(type='researched_membership', role=episode['role'], years=episode['years'],
                                            years_basis=episode['years_basis'],
                                            programme_span_not_asserted=len(set(episode['years'])) == 1,
                                            sources=[proof])))
            if episode.get('student_period_unproven'):
                assert episode['role']=='member'
                facts[-1]['relation']['student_period_unproven']=True
            for key in ['original_source_title', 'source_qualification', 'programme_span_not_asserted']:
                if key in episode:
                    facts[-1]['relation'][key] = episode[key]
        for proof in evidence:
            path = BASE / 'legacy-source-bytes' / proof['sha256']
            if not path.exists():
                capture = helpers['original'](proof['url'], proof['sha256']); assert capture is not None, proof
                path.write_bytes(capture['raw'])
            raw = path.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == proof['sha256']
            assert R.norm_text(proof['quote']) in R.page_text(raw), (finding['case_id'], proof)
        annotations.append(dict(pi=pi, student=sid,
                                reason_append=finding['finding'] + ' ' + ' '.join(finding['held_claims']),
                                evidence=evidence))
    assert source_path.read_bytes() == source_bytes, 'Source facts changed during preparation; rerun against the completed file.'
    out = BASE / 'reviewed-retained-cohort-supplement.json'
    out.write_text(json.dumps(dict(status='proposed_exact_consolidated_batch_still_requires_review',
                                   independent_source_facts_sha256=hashlib.sha256(source_bytes).hexdigest(),
                                   facts=facts, holds=[], replace_pages=[], annotations=annotations,
                                   remove_relation_hashes=removals, flag_prepared_relation_hashes=prepared_flags), indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), retained_relations_reworked=len(removals), prepared_generic_period_flags=len(prepared_flags), source_bound_episodes=len(facts))))


if __name__ == '__main__':
    main()

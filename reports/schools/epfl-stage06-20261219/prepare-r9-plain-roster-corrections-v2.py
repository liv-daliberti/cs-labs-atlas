"""Qualify outbound programme associations without inventing PI lab membership."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    old_path = REPORT / 'proposed-r9-plain-roster-corrections.v1.json'
    assert sha(old_path) == '3dabc2caafd4df2188da6189c70013502d3a7c04c4bdba54ef5595861def6b0f'
    result = copy.deepcopy(json.loads(old_path.read_text()))
    fact_path = REPORT / 'independent-r9-dlab-aimm-csft-source-facts.json'
    assert sha(fact_path) == 'd64b54d081d0d5a01057bb1f5ed5de6f162742d6c17471d627d4ba0028158f31'
    facts = json.loads(fact_path.read_text())
    texts = {}
    for receipt in facts['source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt['sha256']
        texts[receipt['url'], receipt['sha256']] = R.page_text(raw)
    native = {(pi, r['person']): r for pi, rows in R._students('epfl').items() for r in rows}
    raw = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    active = list(E.find('epfl', 'student-corrections.json'))
    compiled = []
    for f in facts['source_findings']:
        if f['kind'] != 'exchange_destination_does_not_establish_inbound_PI_hosting':
            continue
        key = f['pi'], f['person']
        row = native[key]
        assert row == f['native_full_row']
        assert all(r.get('role') in {'visiting', 'visitor'} for r in row['relations'])
        pre = raw[key]
        old = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        evidence = []
        for obs in f['source_observations']:
            assert obs['canonical_role_lead'] == 'external_or_other_PI_exchange_association_only'
            for k in ('source', 'role_heading_source', 'time_or_section_source'):
                p = obs[k]
                assert R.norm_text(p['quote']) in texts[p['url'], p['sha256']], p
                if p not in evidence:
                    evidence.append(p)
        reason = 'Complete original source proves an exchange/alumni programme association and names the external or other-EPFL-unit destination. It does not establish this PI research-lab hosting, inbound visit or personal advising at those dates. Remove only the unsupported active lab claim; retain every positive literal programme/destination/year fact as held provenance. No absence, nonmembership or negative student-history assertion.'
        decision = dict(school='epfl', pi=key[0], student=key[1], action='drop', expected_member_sha256=pre['expected_member_sha256'], reason=reason, evidence=evidence, source_holds=[dict(complete_positive_source_observations=f['source_observations'], previous_native_relations=row['relations'], no_absence_inference=True, positive_other_unit_context_preserved=True, research_host_scope_unproven=True)])
        result['correction_cases'].append(dict(case_id=f'{key[0]}|{key[1]}|R9-outbound-exchange-scope', name=row['name'], correction=decision, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, source_finding_ids=[f['finding_id']]))
        compiled.append(f['finding_id'])
    assert len(compiled) == 7
    result['qualified_uncompiled_findings'] = [f for f in result['qualified_uncompiled_findings'] if f['finding_id'] not in compiled]
    result['prior_frozen_part'] = dict(file=old_path.name, sha256=sha(old_path), unchanged_correction_cases=7)
    assert result['correction_cases'][:7] == json.loads(old_path.read_text())['correction_cases']
    assert not validate([c['correction'] for c in result['correction_cases']], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    output = REPORT / 'proposed-r9-plain-roster-corrections.v2.json'
    assert not output.exists()
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(corrections=len(result['correction_cases']), held_positive_outbound_associations=7, uncompiled_findings=len(result['qualified_uncompiled_findings']), sha256=sha(output))))


if __name__ == '__main__':
    main()
